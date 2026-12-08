#!/usr/bin/env bash
# Ships the latest main to AWS with one command. Run from the repo root in Git Bash
# (Windows) or any bash shell, inside a Learner Lab session, after pasting this
# session's credentials into ~/.aws/credentials:
#
#   scripts/ship.sh
#
# What it does:
#   1. checks you are on a clean main branch, then git pull
#   2. builds the release zip (scripts/build_release.py)
#   3. uploads it and points the app and worker stacks at it (scripts/deploy.sh app worker)
#   4. replaces the servers one at a time, cer-web-asg first, then cer-worker-asg: for each
#      old server it adds a new one (set-desired-capacity + 1), waits until it is InService
#      (and healthy in cer-web-tg for the web group), then removes an old one in the new
#      server's AZ (terminate-instance-in-auto-scaling-group --should-decrement-desired-capacity).
#      AZ rebalancing is suspended meanwhile and resumed afterwards, even on failure; an old
#      server that Auto Scaling already removed is skipped.
#      Learner Lab denies instance refreshes, so the script does this itself. If Learner Lab
#      also denies those two calls, it falls back to terminating one old server at a time and
#      waiting until Auto Scaling's replacement is healthy. It prints which method it used.
#   5. prints /health and the version the load balancer now serves
# The database schema is updated by each new web server as it starts
# (flask safe-upgrade in deploy/cer-web.service), so there is no manual database step.
#
# Settings (environment variables, all optional):
#   PYTHON=python       Python used to build the release (default: python, else python3, else py)
#   REFRESH_TIMEOUT=2700  seconds to wait for all servers to be replaced (default 45 minutes)
#   POLL_SECONDS=30     seconds between status checks
set -euo pipefail
export MSYS_NO_PATHCONV=1          # stop Git Bash rewriting /paths into Windows paths
export AWS_DEFAULT_REGION=us-east-1
export AWS_PAGER=""

cd "$(dirname "$0")/.."
POLL_SECONDS=${POLL_SECONDS:-30}
REFRESH_TIMEOUT=${REFRESH_TIMEOUT:-2700}

aws_text() { aws "$@" --output text | tr -d '\r'; }
fail() { echo "ship.sh: $*" >&2; exit 1; }

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  sed -n '2,28p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi

# ---------------------------------------------------------------- 1. clean main
echo "== checking the working tree"
branch=$(git rev-parse --abbrev-ref HEAD)
[ "$branch" = "main" ] || fail "you are on branch '$branch'; switch to main first (git checkout main)"
if [ -n "$(git status --porcelain)" ]; then
  git status --short
  fail "you have uncommitted changes; commit or stash them first, so the release matches a commit"
fi
echo "== git pull"
git pull --ff-only

# Check the AWS credentials early (they expire with the Learner Lab session).
ACCOUNT=$(aws_text sts get-caller-identity --query Account) \
  || fail "AWS credentials are missing or expired: paste this lab session's credentials into ~/.aws/credentials"
echo "Account ${ACCOUNT}, region ${AWS_DEFAULT_REGION}"

# ------------------------------------------------------------ 2. build release
echo "== building the release"
if [ -z "${PYTHON:-}" ]; then
  for candidate in python python3 py; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" --version >/dev/null 2>&1; then
      PYTHON=$candidate; break
    fi
  done
fi
[ -n "${PYTHON:-}" ] || fail "Python not found; install Python 3.12 or set PYTHON=/path/to/python"
VERSION=$(git rev-parse --short HEAD)
"$PYTHON" scripts/build_release.py
RELEASE_ZIP="build/app-${VERSION}.zip"
[ -f "$RELEASE_ZIP" ] || fail "expected $RELEASE_ZIP after the build, but it is not there"

# ------------------------------------------------- 3. upload and update stacks
echo "== deploying release ${VERSION}"
RELEASE_ZIP="$RELEASE_ZIP" scripts/deploy.sh app worker

# ---------------------------------------------------- 4. replace the servers
# Learner Lab's service control policy denies autoscaling:StartInstanceRefresh, so the
# servers are replaced here, one at a time, web group first. New servers start from the
# launch template that step 3 just updated, so they run the new release.
is_denied() { grep -Eq 'AccessDenied|UnauthorizedOperation|not authorized'; }

STARTED=$(date +%s)
METHOD=""            # scale-up, or terminate-only once Learner Lab refuses scale-up
USED_SCALE_UP=0; USED_TERMINATE=0
TG_ARN=""            # target group of the group being replaced (web only)
ORIGINAL_DESIRED=""  # desired count of the group being replaced, for the failure message

group_instances() {   # group_instances <asg>: one "<id> <lifecycle state> <health> <AZ>" line each
  aws_text autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$1" \
    --query "AutoScalingGroups[0].Instances[].[InstanceId,LifecycleState,HealthStatus,AvailabilityZone]"
}

healthy_targets() {   # the instance IDs that cer-web-tg reports as healthy, one per line
  [ -n "$TG_ARN" ] || return 0
  aws_text elbv2 describe-target-health --target-group-arn "$TG_ARN" \
    --query "TargetHealthDescriptions[?TargetHealth.State=='healthy'].Target.Id" | tr '\t' '\n'
}

check_timeout() {   # check_timeout <asg>
  if [ $(( $(date +%s) - STARTED )) -ge "$REFRESH_TIMEOUT" ]; then
    fail "$1: servers still not ready after $(( REFRESH_TIMEOUT / 60 )) minutes. Old servers are only removed after their replacement is ready, so the servers in service keep serving. Look at the group's 'Activity' and 'Instance management' tabs in the EC2 console and at the new instance's /var/log/cer/app.log and 'journalctl -u cer-web' (Session Manager); a failing 'flask safe-upgrade' (database migration) stops the new web server on purpose. Make sure the group's desired capacity is back to ${ORIGINAL_DESIRED}: aws autoscaling set-desired-capacity --auto-scaling-group-name $1 --desired-capacity ${ORIGINAL_DESIRED}"
  fi
}

# wait_until <asg> <count> [<old id>] [balanced]: waits until the group has exactly <count>
# servers, all InService and Healthy (for the web group also healthy in cer-web-tg), and
# <old id> has left. With "balanced", the AZs must also differ by at most one server.
wait_until() {
  local asg=$1 want=$2 gone=${3:-} balanced=${4:-} lines targets total ready waiting gone_seen
  local id state health az spread
  while :; do
    lines=$(group_instances "$asg") \
      || fail "could not read $asg (have the lab credentials expired?). Check the group in the EC2 console."
    targets=$(healthy_targets) \
      || fail "could not read the cer-web-tg target health (have the lab credentials expired?)."
    total=0; ready=0; waiting=""; gone_seen=0
    while read -r id state health az; do
      [ -n "$id" ] && [ "$id" != "None" ] || continue
      total=$((total + 1))
      [ "$id" = "$gone" ] && gone_seen=1
      if [ "$state" != InService ] || [ "$health" != Healthy ]; then
        waiting+=" $id ($state)"
      elif [ -n "$TG_ARN" ] && ! grep -qx "$id" <<< "$targets"; then
        waiting+=" $id (not healthy in cer-web-tg yet)"
      else
        ready=$((ready + 1))
      fi
    done <<< "$lines"
    spread=0
    if [ -n "$balanced" ]; then
      spread=$(awk '$1 != "None" && $2 !~ /^Terminat/ {n[$4]++}
        END {lo = -1; hi = 0; for (a in n) {if (n[a] > hi) hi = n[a]; if (lo < 0 || n[a] < lo) lo = n[a]}
             if (length(n) == 1 && hi > 1) lo = 0; print hi - (lo < 0 ? 0 : lo)}' <<< "$lines")
      [ "$spread" -le 1 ] || waiting+=" Auto Scaling to even out the AZs"
    fi
    echo "  $asg: $ready of $want ready${waiting:+, waiting for:$waiting}"
    if [ "$gone_seen" -eq 0 ] && [ "$total" -eq "$want" ] && [ "$ready" -eq "$want" ]         && [ "$spread" -le 1 ]; then
      return 0
    fi
    check_timeout "$asg"
    sleep "$POLL_SECONDS"
  done
}

switch_to_terminate_only() {   # switch_to_terminate_only <reason>
  METHOD=terminate-only
  echo "== method: terminate-only ($1)"
  echo "   Each old server is terminated first and Auto Scaling starts its replacement,"
  echo "   so the group runs one server short for a few minutes each time."
}

# in_group <asg> <id>: true if <id> is still in the group and not on its way out
in_group() {
  group_instances "$1" | awk -v id="$2" '$1 == id && $2 !~ /^Terminat/ {found = 1} END {exit !found}'
}

# old_remaining <asg>: "<id> <az>" for each old server still in the group, in list order
old_remaining() {
  local lines id
  lines=$(group_instances "$1") || fail "could not read $1 (have the lab credentials expired?)"
  for id in $OLD; do
    awk -v id="$id" '$1 == id && $2 !~ /^Terminat/ {print $1, $4}' <<< "$lines"
  done
}

set_desired() {   # set_desired <asg> <count>
  aws autoscaling set-desired-capacity --auto-scaling-group-name "$1" \
    --desired-capacity "$2" >/dev/null \
    || fail "could not set $1 back to $2 servers; do it in the EC2 console (Auto Scaling group → Edit → Desired capacity $2)"
}

# Auto Scaling's AZRebalance process moves servers between AZs on its own when one AZ has
# more than the other, and can terminate an old server before ship.sh gets to it (first
# real run, 8 Dec). It is suspended while a group is replaced and resumed afterwards,
# also when ship.sh fails or is stopped (trap below).
SUSPENDED=()
REBALANCE_ON=yes   # no when someone had suspended AZRebalance on the group before ship.sh
resume_rebalancing() {
  local asg
  for asg in ${SUSPENDED[@]+"${SUSPENDED[@]}"}; do
    if aws autoscaling resume-processes --auto-scaling-group-name "$asg" \
        --scaling-processes AZRebalance >/dev/null 2>&1; then
      echo "== $asg: AZ rebalancing resumed"
    else
      echo "ship.sh: could not resume AZ rebalancing on $asg. Run: aws autoscaling resume-processes --auto-scaling-group-name $asg --scaling-processes AZRebalance" >&2
    fi
  done
  SUSPENDED=()
}
trap resume_rebalancing EXIT
trap 'echo "ship.sh: stopped" >&2; exit 130' INT TERM

suspend_rebalancing() {   # suspend_rebalancing <asg>
  local asg=$1 already out
  REBALANCE_ON=yes
  already=$(aws_text autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$asg" \
    --query "AutoScalingGroups[0].SuspendedProcesses[?ProcessName=='AZRebalance'].ProcessName") || already=""
  if [ -n "$already" ] && [ "$already" != None ]; then
    echo "  AZ rebalancing was already suspended on $asg; leaving it suspended"
    REBALANCE_ON=no
  elif out=$(aws autoscaling suspend-processes --auto-scaling-group-name "$asg" \
      --scaling-processes AZRebalance --output text 2>&1); then
    SUSPENDED+=("$asg")
    echo "  AZ rebalancing suspended on $asg until its servers are replaced"
  else
    echo "$out" >&2
    is_denied <<< "$out" || fail "could not suspend AZ rebalancing on $asg; nothing was changed"
    echo "  suspend-processes is denied; continuing (an old server Auto Scaling removes by itself is skipped)"
  fi
}

# replace_by_termination <asg> <old id> <desired>: the fallback for one old server.
replace_by_termination() {
  local asg=$1 id=$2 desired=$3 out
  USED_TERMINATE=1
  if out=$(aws autoscaling terminate-instance-in-auto-scaling-group --instance-id "$id" \
      --no-should-decrement-desired-capacity --output text 2>&1); then
    echo "  terminated $id (terminate-instance-in-auto-scaling-group, desired stays $desired)"
  elif ! in_group "$asg" "$id"; then
    echo "  $id was already replaced by Auto Scaling; skipping it"
  elif is_denied <<< "$out"; then
    echo "  terminate-instance-in-auto-scaling-group is denied too; using ec2 terminate-instances"
    out=$(aws ec2 terminate-instances --instance-ids "$id" --output text 2>&1) || {
      echo "$out" >&2
      fail "could not terminate $id in $asg with either autoscaling or ec2; the old servers keep serving. Terminate it in the EC2 console and run ship.sh again."
    }
    echo "  terminated $id (ec2 terminate-instances, desired stays $desired)"
  else
    echo "$out" >&2
    fail "could not terminate $id in $asg; the old servers keep serving."
  fi
  wait_until "$asg" "$desired" "$id"
}

# replace_group <asg> [<target group name>]
replace_group() {
  local asg=$1 tg=${2:-} info desired max count remaining before new_line new_id new_az
  local id id_az out n=0
  TG_ARN=""
  if [ -n "$tg" ]; then
    TG_ARN=$(aws_text elbv2 describe-target-groups --names "$tg" \
      --query "TargetGroups[0].TargetGroupArn") || fail "could not find the target group $tg"
  fi
  info=$(aws_text autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$asg" \
    --query "AutoScalingGroups[0].[DesiredCapacity,MaxSize]") \
    || fail "could not read $asg (have the lab credentials expired?)"
  read -r desired max <<< "$info"
  [[ "$desired" =~ ^[0-9]+$ ]] || fail "Auto Scaling group $asg not found; is its stack deployed?"
  ORIGINAL_DESIRED=$desired

  echo "== $asg: checking the current servers are ready (desired $desired, max $max)"
  suspend_rebalancing "$asg"
  wait_until "$asg" "$desired"
  OLD=$(group_instances "$asg" | awk '$1 != "None" && $2 == "InService" {print $1}')
  count=$(wc -w <<< "$OLD" | tr -d ' ')
  echo "== $asg: replacing $count old server(s) one at a time:" $OLD

  while :; do
    remaining=$(old_remaining "$asg")
    [ -n "$remaining" ] || break
    n=$((n + 1))

    if [ "$METHOD" != terminate-only ] && [ $((desired + 1)) -gt "$max" ]; then
      read -r id id_az <<< "$remaining"
      echo "== $asg: replacing $id ($id_az) - the group is at its maximum of $max, so by termination"
      replace_by_termination "$asg" "$id" "$desired"
      continue
    fi

    if [ "$METHOD" != terminate-only ]; then
      before=$(group_instances "$asg" | awk '{print $1}')
      if ! out=$(aws autoscaling set-desired-capacity --auto-scaling-group-name "$asg" \
          --desired-capacity $((desired + 1)) --output text 2>&1); then
        echo "$out" >&2
        is_denied <<< "$out" || fail "could not raise the desired capacity of $asg; nothing was changed, the old servers keep serving."
        switch_to_terminate_only "Learner Lab denies set-desired-capacity"
      else
        if [ -z "$METHOD" ]; then
          METHOD=scale-up
          echo "== method: scale-up (add a new server, wait until it is healthy, then remove an old one in the same AZ)"
        fi
        echo "== $asg: adding a new server ($n of $count): desired $desired -> $((desired + 1))"
        wait_until "$asg" $((desired + 1))
        new_line=$(group_instances "$asg" | awk -v before="$before" \
          'BEGIN {n = split(before, b, /[ \t\n]+/); for (i = 1; i <= n; i++) seen[b[i]] = 1}
           $2 == "InService" && !($1 in seen) {print $1, $4; exit}')
        read -r new_id new_az <<< "$new_line"
        remaining=$(old_remaining "$asg")
        if [ -z "$remaining" ]; then
          echo "  the remaining old servers were already replaced by Auto Scaling; desired back to $desired"
          set_desired "$asg" "$desired"
          wait_until "$asg" "$desired"
          USED_SCALE_UP=1
          break
        fi
        # Remove an old server in the new one's AZ, so both AZs keep the same number.
        id=$(awk -v az="$new_az" '$2 == az {print $1; exit}' <<< "$remaining")
        if [ -z "$id" ]; then
          # No old server left in that AZ. Removing one elsewhere would leave the AZs uneven,
          # and evening them out later briefly costs a server. Instead: terminate an old one
          # without lowering the size, so Auto Scaling starts its replacement in that old
          # server's AZ, then lower the size; Auto Scaling then removes a server from the
          # fuller AZ. Capacity never drops below the normal size.
          read -r id id_az <<< "$remaining"
          echo "  new server ${new_id:-?} is ready in ${new_az:-?}, where no old server is left;"
          echo "  terminating old $id ($id_az) without lowering the size, so its replacement starts in $id_az"
          if out=$(aws autoscaling terminate-instance-in-auto-scaling-group --instance-id "$id"               --no-should-decrement-desired-capacity --output text 2>&1); then
            :
          elif ! in_group "$asg" "$id"; then
            echo "  $id was already replaced by Auto Scaling; skipping it"
          else
            echo "$out" >&2
            fail "could not remove $id from $asg. The group now has one extra server; set it back with: aws autoscaling set-desired-capacity --auto-scaling-group-name $asg --desired-capacity $desired"
          fi
          wait_until "$asg" $((desired + 1)) "$id"
          echo "  desired back to $desired (Auto Scaling removes one server from the fuller AZ)"
          set_desired "$asg" "$desired"
          wait_until "$asg" "$desired"
          USED_SCALE_UP=1
          continue
        fi
        id_az=$(awk -v id="$id" '$1 == id {print $2}' <<< "$remaining")
        echo "  new server ${new_id:-?} is ready in ${new_az:-?}; removing old $id ($id_az)"
        if out=$(aws autoscaling terminate-instance-in-auto-scaling-group --instance-id "$id" \
            --should-decrement-desired-capacity --output text 2>&1); then
          echo "  terminating old $id; desired back to $desired"
          USED_SCALE_UP=1
          wait_until "$asg" "$desired" "$id"
          continue
        fi
        if ! in_group "$asg" "$id"; then
          echo "  $id was already replaced by Auto Scaling; skipping it, desired back to $desired"
          set_desired "$asg" "$desired"
          wait_until "$asg" "$desired" "$id"
          USED_SCALE_UP=1
          continue
        fi
        echo "$out" >&2
        is_denied <<< "$out" || fail "could not remove $id from $asg. The group now has one extra server; set it back with: aws autoscaling set-desired-capacity --auto-scaling-group-name $asg --desired-capacity $desired"
        # Put the group back to its size; Auto Scaling removes one server (possibly the new one).
        set_desired "$asg" "$desired"
        echo "  desired back to $desired"
        wait_until "$asg" "$desired"
        switch_to_terminate_only "Learner Lab denies terminate-instance-in-auto-scaling-group"
        continue
      fi
    fi
    remaining=$(old_remaining "$asg")
    [ -n "$remaining" ] || break
    read -r id id_az <<< "$remaining"
    echo "== $asg: replacing $id ($id_az) by termination"
    replace_by_termination "$asg" "$id" "$desired"
  done
  echo "== $asg: all $count old server(s) replaced"
  if [ "${#SUSPENDED[@]}" -gt 0 ] || [ "$REBALANCE_ON" = yes ]; then
    resume_rebalancing
    # If the last new server landed in an AZ that had no old server left, the AZs are now
    # uneven; Auto Scaling evens them out (launching first), so wait for that too.
    wait_until "$asg" "$desired" "" balanced
  fi
}

echo "== replacing the servers (checking every ${POLL_SECONDS} s; usually 10-20 minutes)"
replace_group cer-web-asg cer-web-tg
replace_group cer-worker-asg
if [ "$USED_SCALE_UP$USED_TERMINATE" = 10 ]; then
  echo "== servers replaced using: scale-up (new server first, then the old one removed)"
elif [ "$USED_SCALE_UP$USED_TERMINATE" = 01 ]; then
  echo "== servers replaced using: terminate-only fallback (old server terminated, Auto Scaling replaced it)"
elif [ "$USED_SCALE_UP$USED_TERMINATE" = 11 ]; then
  echo "== servers replaced using: scale-up for some servers, terminate-only fallback for the rest"
else
  echo "== no servers needed replacing"
fi

# ------------------------------------------------------------ 5. confirm live
ALB=$(aws_text cloudformation describe-stacks --stack-name cer-app \
  --query "Stacks[0].Outputs[?OutputKey=='LoadBalancerDns'].OutputValue")
echo "== /health from http://${ALB}"
curl -sS -m 15 "http://${ALB}/health" || true
echo
# The version is shown in every page footer ("version <code>abc1234</code>").
served=$(curl -sS -m 15 "http://${ALB}/" | tr -d '\r' \
  | sed -n 's/.*version <code>\([^<]*\)<\/code>.*/\1/p' | head -n 1 || true)
echo "Expected version: ${VERSION}"
echo "Served version:   ${served:-unknown}"
if [ "$served" = "$VERSION" ]; then
  echo "Shipped: version ${VERSION} is live at http://${ALB}"
else
  echo "Warning: the load balancer did not report version ${VERSION} yet; refresh the page in a minute and check the footer." >&2
  exit 1
fi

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
#      (and healthy in cer-web-tg for the web group), then removes the old one
#      (terminate-instance-in-auto-scaling-group --should-decrement-desired-capacity).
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
  sed -n '2,26p' "$0" | sed 's/^# \{0,1\}//'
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

group_instances() {   # group_instances <asg>: one "<id> <lifecycle state> <health>" line each
  aws_text autoscaling describe-auto-scaling-groups --auto-scaling-group-names "$1" \
    --query "AutoScalingGroups[0].Instances[].[InstanceId,LifecycleState,HealthStatus]"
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

# wait_until <asg> <count> [<old id>]: waits until the group has exactly <count> servers, all
# InService and Healthy (for the web group also healthy in cer-web-tg), and <old id> has left.
wait_until() {
  local asg=$1 want=$2 gone=${3:-} lines targets total ready waiting gone_seen id state health
  while :; do
    lines=$(group_instances "$asg") \
      || fail "could not read $asg (have the lab credentials expired?). Check the group in the EC2 console."
    targets=$(healthy_targets) \
      || fail "could not read the cer-web-tg target health (have the lab credentials expired?)."
    total=0; ready=0; waiting=""; gone_seen=0
    while read -r id state health; do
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
    echo "  $asg: $ready of $want ready${waiting:+, waiting for:$waiting}"
    if [ "$gone_seen" -eq 0 ] && [ "$total" -eq "$want" ] && [ "$ready" -eq "$want" ]; then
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

# replace_by_termination <asg> <old id> <desired>: the fallback for one old server.
replace_by_termination() {
  local asg=$1 id=$2 desired=$3 out
  USED_TERMINATE=1
  if ! group_instances "$asg" | awk '{print $1}' | grep -qx "$id"; then
    echo "  $id already left the group"
  elif out=$(aws autoscaling terminate-instance-in-auto-scaling-group --instance-id "$id" \
      --no-should-decrement-desired-capacity --output text 2>&1); then
    echo "  terminated $id (terminate-instance-in-auto-scaling-group, desired stays $desired)"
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
  local asg=$1 tg=${2:-} info desired max old count n=0 id out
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
  wait_until "$asg" "$desired"
  old=$(group_instances "$asg" | awk '$1 != "None" && $2 == "InService" {print $1}')
  count=$(wc -w <<< "$old" | tr -d ' ')
  echo "== $asg: replacing $count old server(s) one at a time:" $old

  for id in $old; do
    n=$((n + 1))
    echo "== $asg: replacing $id ($n of $count)"
    if [ "$METHOD" != terminate-only ] && [ $((desired + 1)) -gt "$max" ]; then
      echo "  $asg is already at its maximum of $max, so this server is replaced by termination"
      replace_by_termination "$asg" "$id" "$desired"
      continue
    fi
    if [ "$METHOD" != terminate-only ]; then
      if ! out=$(aws autoscaling set-desired-capacity --auto-scaling-group-name "$asg" \
          --desired-capacity $((desired + 1)) --output text 2>&1); then
        echo "$out" >&2
        is_denied <<< "$out" || fail "could not raise the desired capacity of $asg; nothing was changed, the old servers keep serving."
        switch_to_terminate_only "Learner Lab denies set-desired-capacity"
      else
        if [ -z "$METHOD" ]; then
          METHOD=scale-up
          echo "== method: scale-up (add a new server, wait until it is healthy, then remove an old one)"
        fi
        echo "  desired $desired -> $((desired + 1)); waiting for the new server"
        wait_until "$asg" $((desired + 1))
        if out=$(aws autoscaling terminate-instance-in-auto-scaling-group --instance-id "$id" \
            --should-decrement-desired-capacity --output text 2>&1); then
          echo "  terminating old $id; desired back to $desired"
          USED_SCALE_UP=1
          wait_until "$asg" "$desired" "$id"
          continue
        fi
        echo "$out" >&2
        is_denied <<< "$out" || fail "could not remove $id from $asg. The group now has one extra server; set it back with: aws autoscaling set-desired-capacity --auto-scaling-group-name $asg --desired-capacity $desired"
        # Put the group back to its size; Auto Scaling removes one server (possibly the new one).
        aws autoscaling set-desired-capacity --auto-scaling-group-name "$asg" \
          --desired-capacity "$desired" >/dev/null \
          || fail "could not set $asg back to $desired servers; do it in the EC2 console"
        echo "  desired back to $desired"
        wait_until "$asg" "$desired"
        switch_to_terminate_only "Learner Lab denies terminate-instance-in-auto-scaling-group"
      fi
    fi
    replace_by_termination "$asg" "$id" "$desired"
  done
  echo "== $asg: all $count server(s) replaced"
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

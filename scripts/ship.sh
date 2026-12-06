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
#   4. replaces the servers with an instance refresh on cer-web-asg and cer-worker-asg
#      (half stay in service at all times) and waits until both finish
#   5. prints /health and the version the load balancer now serves
# The database schema is updated by each new web server as it starts
# (flask safe-upgrade in deploy/cer-web.service), so there is no manual database step.
#
# Settings (environment variables, all optional):
#   PYTHON=python       Python used to build the release (default: python, else python3, else py)
#   REFRESH_TIMEOUT=2700  seconds to wait for the instance refreshes (default 45 minutes)
set -euo pipefail
export MSYS_NO_PATHCONV=1          # stop Git Bash rewriting /paths into Windows paths
export AWS_DEFAULT_REGION=us-east-1
export AWS_PAGER=""

cd "$(dirname "$0")/.."
ASGS=(cer-web-asg cer-worker-asg)
POLL_SECONDS=30
REFRESH_TIMEOUT=${REFRESH_TIMEOUT:-2700}

aws_text() { aws "$@" --output text | tr -d '\r'; }
fail() { echo "ship.sh: $*" >&2; exit 1; }

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'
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

# ------------------------------------------------------- 4. instance refreshes
start_refresh() {   # start_refresh <asg>; prints the refresh id
  local asg=$1 out
  if ! out=$(aws autoscaling start-instance-refresh --auto-scaling-group-name "$asg" \
      --preferences '{"MinHealthyPercentage":50,"InstanceWarmup":300}' \
      --query InstanceRefreshId --output text 2>&1); then
    echo "$out" >&2
    if echo "$out" | grep -q InstanceRefreshInProgress; then
      fail "a refresh is already running on $asg; wait for it to finish (or cancel it with: aws autoscaling cancel-instance-refresh --auto-scaling-group-name $asg) and run ship.sh again"
    fi
    fail "could not start the instance refresh on $asg"
  fi
  echo "$out" | tr -d '\r'
}

declare -A REFRESH_ID DONE
for asg in "${ASGS[@]}"; do
  echo "== starting instance refresh on $asg"
  REFRESH_ID[$asg]=$(start_refresh "$asg")
  DONE[$asg]=""
  echo "  refresh ${REFRESH_ID[$asg]}"
done

echo "== waiting for the new servers (checking every ${POLL_SECONDS} s; usually 10-15 minutes)"
started=$(date +%s)
while :; do
  pending=0
  for asg in "${ASGS[@]}"; do
    [ -n "${DONE[$asg]}" ] && continue
    line=$(aws_text autoscaling describe-instance-refreshes \
      --auto-scaling-group-name "$asg" --instance-refresh-ids "${REFRESH_ID[$asg]}" \
      --query "InstanceRefreshes[0].[Status,PercentageComplete,StatusReason]") \
      || fail "could not read the refresh status for $asg (have the lab credentials expired?). The refresh keeps running in AWS; check it in the EC2 console."
    IFS=$'\t' read -r status percent reason <<< "$line"
    [ "$percent" = "None" ] && percent=0
    case "$status" in
      Successful)
        echo "  $asg: done (100%)"
        DONE[$asg]=ok ;;
      Failed|Cancelled|Cancelling|RollbackInProgress|RollbackFailed|RollbackSuccessful)
        echo "  $asg: $status"
        [ "$reason" != "None" ] && echo "  reason: $reason"
        fail "the instance refresh on $asg did not succeed. The old servers that were still running keep serving. Check the new instance's /var/log/cer/app.log and 'journalctl -u cer-web' (Session Manager); a failing 'flask safe-upgrade' (database migration) stops the new web server on purpose." ;;
      *)
        echo "  $asg: $status, ${percent}% complete"
        pending=1 ;;
    esac
  done
  [ "$pending" -eq 0 ] && break
  if [ $(( $(date +%s) - started )) -ge "$REFRESH_TIMEOUT" ]; then
    fail "still not finished after $(( REFRESH_TIMEOUT / 60 )) minutes. Look at the Auto Scaling group's 'Instance refresh' tab in the EC2 console; cancel with: aws autoscaling cancel-instance-refresh --auto-scaling-group-name <asg>"
  fi
  sleep "$POLL_SECONDS"
done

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

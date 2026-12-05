#!/usr/bin/env bash
# Deploys the CloudFormation stacks in order. Run from the repo root in Git Bash
# (Windows) or any bash shell, after pasting this session's credentials into
# ~/.aws/credentials.
#
#   scripts/deploy.sh all                    # every layer, in order
#   scripts/deploy.sh app worker monitoring  # only these layers
#
# Settings (environment variables):
#   RELEASE_ZIP=build/app-<hash>.zip  upload this zip to s3://cer-<account>/deploy/ and use it
#   RELEASE_KEY=deploy/app-<hash>.zip use a zip already in the bucket
#                                     (neither: app/worker keep the release they already run)
#   ALERT_EMAILS=a@x.com[,b@y.com]    one or two alert emails; needed the first time cer-monitoring is deployed
#
# Layers: network security data app worker monitoring
set -euo pipefail
export MSYS_NO_PATHCONV=1          # stop Git Bash rewriting /cer/... into Windows paths
export AWS_DEFAULT_REGION=us-east-1
export AWS_PAGER=""

cd "$(dirname "$0")/.."
TAGS=(Project=CSC3074 Owner=Jaime)
ORDER=(network security data app worker monitoring)

aws_text() { aws "$@" --output text | tr -d '\r'; }

if [ $# -eq 0 ]; then
  sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'
  exit 1
fi
if [ "$1" = "all" ]; then LAYERS=("${ORDER[@]}"); else LAYERS=("$@"); fi

ACCOUNT=$(aws_text sts get-caller-identity --query Account)
BUCKET="cer-${ACCOUNT}"
echo "Account ${ACCOUNT}, region ${AWS_DEFAULT_REGION}, layers: ${LAYERS[*]}"

ensure_secret() {   # create a SecureString once; never overwrite it
  local name=$1 bytes=$2
  if aws ssm get-parameter --name "$name" >/dev/null 2>&1; then
    echo "  $name exists (kept)"
  else
    aws ssm put-parameter --name "$name" --type SecureString \
      --value "$(openssl rand -hex "$bytes")" >/dev/null
    echo "  $name created"
  fi
}

ensure_db_running() {
  local status
  status=$(aws_text rds describe-db-instances --db-instance-identifier cer-db \
    --query "DBInstances[0].DBInstanceStatus" 2>/dev/null || echo missing)
  case "$status" in
    available) ;;
    stopped)
      echo "  cer-db is stopped; starting it (about 5 minutes)"
      aws rds start-db-instance --db-instance-identifier cer-db >/dev/null
      aws rds wait db-instance-available --db-instance-identifier cer-db ;;
    missing) echo "cer-db not found: deploy the data layer first" >&2; exit 1 ;;
    *)
      echo "  cer-db is ${status}; waiting until it is available"
      aws rds wait db-instance-available --db-instance-identifier cer-db ;;
  esac
}

deploy_stack() {   # deploy_stack <layer> [Key=Value ...]
  local layer=$1; shift
  echo "== cer-${layer}"
  local args=(cloudformation deploy --stack-name "cer-${layer}"
              --template-file "infrastructure/${layer}.yaml"
              --tags "${TAGS[@]}" --no-fail-on-empty-changeset)
  if [ $# -gt 0 ]; then args+=(--parameter-overrides "$@"); fi
  aws "${args[@]}"
}

# Upload a new release once, just before the first app or worker layer
# (so a first "all" run creates the bucket before uploading to it).
upload_release_once() {
  if [ -n "${RELEASE_ZIP:-}" ]; then
    RELEASE_KEY="deploy/$(basename "$RELEASE_ZIP")"
    echo "== uploading $RELEASE_ZIP to s3://${BUCKET}/${RELEASE_KEY}"
    aws s3 cp "$RELEASE_ZIP" "s3://${BUCKET}/${RELEASE_KEY}"
    RELEASE_ZIP=""
  fi
  RELEASE_PARAMS=()
  if [ -n "${RELEASE_KEY:-}" ]; then RELEASE_PARAMS=("ReleaseKey=${RELEASE_KEY}"); fi
}

# A new app or worker stack needs a release. With none given, reuse the one the
# other tier already runs, so "deploy.sh worker" works after "deploy.sh app".
release_for_new_stack() {
  local layer=$1 other
  [ ${#RELEASE_PARAMS[@]} -gt 0 ] && return
  aws cloudformation describe-stacks --stack-name "cer-${layer}" >/dev/null 2>&1 && return
  if [ "$layer" = app ]; then other=cer-worker; else other=cer-app; fi
  local key
  key=$(aws_text cloudformation describe-stacks --stack-name "$other"     --query "Stacks[0].Parameters[?ParameterKey=='ReleaseKey'].ParameterValue" 2>/dev/null || true)
  if [ -n "$key" ] && [ "$key" != "None" ]; then
    echo "  using the release ${other} runs: ${key}"
    RELEASE_PARAMS=("ReleaseKey=${key}")
  else
    echo "cer-${layer} is new: give RELEASE_ZIP=build/app-<hash>.zip or RELEASE_KEY=deploy/app-<hash>.zip" >&2
    exit 1
  fi
}

for layer in "${LAYERS[@]}"; do
  case "$layer" in
    network|security)
      deploy_stack "$layer" ;;
    data)
      echo "== secrets"
      ensure_secret /cer/db/password 16
      ensure_secret /cer/app/secret_key 32   # one key for every server
      deploy_stack data ;;
    app|worker)
      ensure_db_running
      upload_release_once
      release_for_new_stack "$layer"
      deploy_stack "$layer" "${RELEASE_PARAMS[@]}" ;;
    monitoring)
      if [ -n "${ALERT_EMAILS:-}" ]; then
        IFS=, read -r first second _ <<< "$ALERT_EMAILS"
        deploy_stack monitoring "AlertEmail=${first}" "SecondAlertEmail=${second:-}"
      else
        deploy_stack monitoring
      fi ;;
    *) echo "Unknown layer: $layer (use: ${ORDER[*]} or all)" >&2; exit 1 ;;
  esac
done

if aws cloudformation describe-stacks --stack-name cer-app >/dev/null 2>&1; then
  echo
  echo "Load balancer: http://$(aws_text cloudformation describe-stacks --stack-name cer-app \
    --query "Stacks[0].Outputs[?OutputKey=='LoadBalancerDns'].OutputValue")"
fi

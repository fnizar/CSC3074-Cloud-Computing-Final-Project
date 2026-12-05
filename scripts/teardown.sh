#!/usr/bin/env bash
# End of every lab session: delete the stacks that cost the most and stop RDS.
#
#   scripts/teardown.sh              # delete cer-monitoring, cer-worker, cer-app; stop cer-db
#   scripts/teardown.sh --everything # end of the project only: also delete cer-data,
#                                    # cer-security, cer-network and the two secrets
#
# --everything needs the bucket emptied first (S3 console -> Empty, which also
# removes old versions). RDS takes a final snapshot when cer-data is deleted.
set -euo pipefail
export MSYS_NO_PATHCONV=1
export AWS_DEFAULT_REGION=us-east-1
export AWS_PAGER=""

delete_stack() {
  local stack=$1
  if aws cloudformation describe-stacks --stack-name "$stack" >/dev/null 2>&1; then
    echo "== deleting $stack"
    aws cloudformation delete-stack --stack-name "$stack"
    aws cloudformation wait stack-delete-complete --stack-name "$stack"
  else
    echo "== $stack not found (skipped)"
  fi
}

# Reverse order: later stacks import values from earlier ones.
delete_stack cer-monitoring
delete_stack cer-worker
delete_stack cer-app

if [ "${1:-}" != "--everything" ]; then
  status=$(aws rds describe-db-instances --db-instance-identifier cer-db \
    --query "DBInstances[0].DBInstanceStatus" --output text 2>/dev/null | tr -d '\r' || true)
  if [ "$status" = "available" ]; then
    aws rds stop-db-instance --db-instance-identifier cer-db >/dev/null
    echo "== cer-db stopping (it restarts by itself after 7 days: stop it again each week)"
  elif [ "$status" = "stopped" ]; then
    echo "== cer-db is already stopped"
  else
    echo "== cer-db is ${status:-not found}; stop it later if it is running"
  fi
  echo "Done. Note the credit balance, then click End Lab."
  exit 0
fi

read -r -p "Delete cer-data, cer-security, cer-network and the secrets? Type DELETE: " answer
[ "$answer" = "DELETE" ] || { echo "Cancelled."; exit 1; }
delete_stack cer-data
delete_stack cer-security
delete_stack cer-network
aws ssm delete-parameter --name /cer/db/password 2>/dev/null || true
aws ssm delete-parameter --name /cer/app/secret_key 2>/dev/null || true
echo "Everything deleted."

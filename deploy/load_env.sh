#!/bin/bash
# Runs as root before the app starts (ExecStartPre in the systemd services).
# Reads every /cer/ parameter from SSM Parameter Store and writes them to
# /etc/cer/app.env as environment variables, readable only by root:
#   /cer/db/host -> DB_HOST, /cer/app/secret_key -> APP_SECRET_KEY, and so on.
set -euo pipefail
mkdir -p /etc/cer
aws ssm get-parameters-by-path --region us-east-1 --path /cer/ --recursive --with-decryption \
  --query "Parameters[*].[Name,Value]" --output text |
while IFS=$'\t' read -r name value; do
  key=$(echo "${name#/cer/}" | tr '/a-z' '_A-Z')
  echo "${key}=${value}"
done > /etc/cer/app.env
echo "AWS_REGION=us-east-1" >> /etc/cer/app.env
chmod 600 /etc/cer/app.env

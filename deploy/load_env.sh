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

# TLS to RDS: fetch Amazon's public RDS certificate bundle once, so the app can
# encrypt its database connection and check it is really talking to RDS.
CA=/etc/cer/rds-global-bundle.pem
if [ ! -s "$CA" ]; then
  curl -fsS --retry 3 -m 20 -o "$CA.tmp" https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem \
    && grep -q "BEGIN CERTIFICATE" "$CA.tmp" && mv "$CA.tmp" "$CA" || rm -f "$CA.tmp"
fi
if [ -s "$CA" ]; then
  chmod 644 "$CA"
  echo "DB_SSL_CA=$CA" >> /etc/cer/app.env
else
  echo "load_env.sh: WARNING could not download the RDS CA bundle; connecting without TLS" >&2
fi
chmod 600 /etc/cer/app.env

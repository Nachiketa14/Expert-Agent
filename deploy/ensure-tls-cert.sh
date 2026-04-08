#!/bin/bash

echo "Checking TLS certificate..."

CERT_NAME="expertagent.aiwdts.com"
DOMAIN="expertagent.aiwdts.com"
LE_EMAIL="${LETSENCRYPT_EMAIL:-admin@aiwdts.com}"
CERT_PATH="/etc/letsencrypt/live/${CERT_NAME}/fullchain.pem"

if [ ! -f "$CERT_PATH" ]; then
  echo "Certificate not found. Creating new certificate..."
  certbot certonly \
    --nginx \
    --non-interactive \
    --agree-tos \
    -m "$LE_EMAIL" \
    -d "$DOMAIN" \
    --cert-name "$CERT_NAME"
else
  EXPIRY_DATE="$(openssl x509 -enddate -noout -in "$CERT_PATH" | cut -d= -f2)"
  if [ -z "$EXPIRY_DATE" ]; then
    echo "ERROR: Could not read certificate expiry date"
    exit 1
  fi

  EXPIRY_EPOCH="$(date -d "$EXPIRY_DATE" +%s)"
  NOW_EPOCH="$(date +%s)"
  DAYS_LEFT=$(( (EXPIRY_EPOCH - NOW_EPOCH) / 86400 ))

  echo "Certificate expires in ${DAYS_LEFT} day(s)."

  if [ "$DAYS_LEFT" -le 10 ]; then
    echo "Renewing certificate..."
    certbot renew --non-interactive
  else
    echo "Certificate is still valid. Skipping renewal."
  fi
fi

echo "Reloading Nginx..."
systemctl reload nginx

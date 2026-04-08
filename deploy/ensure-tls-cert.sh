#!/bin/bash
set -euo pipefail

CERT_NAME="expertagent.aiwdts.com"
DOMAIN="expertagent.aiwdts.com"
CERT_PATH="/etc/letsencrypt/live/${CERT_NAME}/fullchain.pem"

echo "Checking TLS certificate for ${DOMAIN}..."

ensure_cert() {
  if [ -f "$CERT_PATH" ]; then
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
      certbot renew --cert-name "$CERT_NAME" --non-interactive
    else
      echo "Certificate is still valid. Skipping renewal."
    fi
    return
  fi

  echo "Certificate not found. Creating new certificate using standalone mode..."

  systemctl stop nginx

  certbot certonly --standalone \
    --non-interactive \
    --agree-tos \
    --register-unsafely-without-email \
    -d "$DOMAIN" \
    --cert-name "$CERT_NAME"

  systemctl start nginx
}

ensure_cert

echo "Testing nginx config..."
nginx -t

echo "Reloading nginx..."
systemctl reload nginx

echo "Done."

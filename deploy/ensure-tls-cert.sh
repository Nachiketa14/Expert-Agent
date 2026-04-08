#!/bin/bash

echo "Checking TLS certificate..."

CERT_NAME="expertagent.aiwdts.com"
DOMAIN="expertagent.aiwdts.com"
LE_EMAIL="${LETSENCRYPT_EMAIL:-admin@aiwdts.com}"

ensure_cert() {
  # If the cert does not exist yet, create it
  if ! certbot certificates --cert-name "$CERT_NAME" >/dev/null 2>&1; then
    echo "Certificate not found. Creating new certificate..."
    certbot certonly \
      --nginx \
      --non-interactive \
      --agree-tos \
      -m "$LE_EMAIL" \
      -d "$DOMAIN" \
      --cert-name "$CERT_NAME"
    return
  fi

  # Read expiry date and renew only when <= 10 days remain
  EXPIRY_LINE="$(certbot certificates --cert-name "$CERT_NAME" | awk -F': ' '/Expiry Date/ {print $2; exit}')"
  if [ -z "$EXPIRY_LINE" ]; then
    echo "ERROR: Could not determine certificate expiry date"
    exit 1
  fi

  EXPIRY_EPOCH="$(date -d "$EXPIRY_LINE" +%s)"
  NOW_EPOCH="$(date +%s)"
  DAYS_LEFT=$(( (EXPIRY_EPOCH - NOW_EPOCH) / 86400 ))

  echo "Certificate expires in ${DAYS_LEFT} day(s)."

  if [ "$DAYS_LEFT" -le 10 ]; then
    echo "Renewing certificate..."
    certbot renew --non-interactive
  else
    echo "Certificate is valid for more than 10 days. Skipping renewal."
  fi
}

ensure_cert

echo "Reloading Nginx..."
systemctl reload nginx

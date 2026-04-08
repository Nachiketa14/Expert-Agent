#!/bin/bash
set -euo pipefail

APP_DIR="/opt/expert-agent"
cd "$APP_DIR"

echo "Checking deployment files..."
if [ ! -f image.env ]; then
  echo "ERROR: image.env not found in $APP_DIR"
  exit 1
fi

# shellcheck disable=SC1091
. ./image.env

if [ -z "${APP_IMAGE:-}" ]; then
  echo "ERROR: APP_IMAGE is not set"
  exit 1
fi

REGION="${AWS_DEFAULT_REGION:-ap-south-1}"
ACCOUNT_ID=$(echo "$APP_IMAGE" | cut -d'.' -f1)
ECR_REGISTRY="${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"

echo "Logging in to Amazon ECR..."
aws ecr get-login-password --region "$REGION" | docker login \
  --username AWS \
  --password-stdin "$ECR_REGISTRY"

if ! command -v docker-compose >/dev/null 2>&1; then
  echo "docker-compose not found, installing..."
  ARCH=$(uname -m)
  if [ "$ARCH" = "x86_64" ]; then
    URL="https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64"
  elif [ "$ARCH" = "aarch64" ] || [ "$ARCH" = "arm64" ]; then
    URL="https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-aarch64"
  else
    echo "Unsupported architecture: $ARCH"
    exit 1
  fi

  curl -fsSL "$URL" -o /usr/local/bin/docker-compose
  chmod +x /usr/local/bin/docker-compose
fi

cd /opt/expert-agent
set -a
source ./image.env
set +a
echo "Stopping existing container..."
docker-compose down || true

chmod +x "$APP_DIR/deploy/ensure-tls-cert.sh"
bash $APP_DIR/deploy/ensure-tls-cert.sh

echo "Configuring Nginx..."

NGINX_SRC="$APP_DIR/deploy/nginx-expert-agent.conf.example"
NGINX_DEST="/etc/nginx/conf.d/nginx-expert-agent.conf"

if [ ! -f "$NGINX_SRC" ]; then
  echo "ERROR: Nginx config example not found at $NGINX_SRC"
  exit 1
fi

cp "$NGINX_SRC" "$NGINX_DEST"
nginx -t
systemctl restart nginx

echo "Ensuring TLS certificate..."

echo "Pulling latest image..."
docker-compose pull

echo "Starting application..."
docker-compose up -d --remove-orphans

echo "Deployment completed successfully."

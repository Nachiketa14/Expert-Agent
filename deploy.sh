#!/bin/bash
set -euo pipefail

APP_DIR="/opt/expert-agent"
cd "$APP_DIR"

echo "=== Expert-Agent Deployment ==="
echo "Working directory: $APP_DIR"

# Create .env if it doesn't exist
if [ ! -f .env ]; then
  echo "Creating .env file..."
  touch .env
fi

# Fetch Cognito configuration from AWS Parameter Store
echo "Fetching Cognito configuration from Parameter Store..."
REGION="${AWS_DEFAULT_REGION:-ap-south-1}"
SSM_PREFIX="/wdts-expert-agent"

fetch_param() {
  local param_name="$1"
  local decrypt="${2:-false}"
  if [ "$decrypt" = "true" ]; then
    aws ssm get-parameter --name "$param_name" --with-decryption --region "$REGION" --query 'Parameter.Value' --output text 2>/dev/null || echo ""
  else
    aws ssm get-parameter --name "$param_name" --region "$REGION" --query 'Parameter.Value' --output text 2>/dev/null || echo ""
  fi
}

COGNITO_USER_POOL_ID=$(fetch_param "${SSM_PREFIX}/COGNITO_USER_POOL_ID" "false")
COGNITO_CLIENT_ID=$(fetch_param "${SSM_PREFIX}/COGNITO_CLIENT_ID" "false")
COGNITO_CLIENT_SECRET=$(fetch_param "${SSM_PREFIX}/COGNITO_CLIENT_SECRET" "true")

if [ -n "$COGNITO_USER_POOL_ID" ] && [ -n "$COGNITO_CLIENT_ID" ]; then
  echo "Updating .env with Cognito configuration..."
  
  # Remove existing Cognito entries if any
  sed -i '/^COGNITO_/d' .env 2>/dev/null || true
  
  # Append Cognito configuration
  cat >> .env << COGNITOEOF

# Cognito Configuration (auto-configured from Parameter Store)
COGNITO_USER_POOL_ID=$COGNITO_USER_POOL_ID
COGNITO_CLIENT_ID=$COGNITO_CLIENT_ID
COGNITO_CLIENT_SECRET=$COGNITO_CLIENT_SECRET
COGNITO_REGION=$REGION
COGNITOEOF
  
  echo "Cognito configuration added to .env"
else
  echo "WARNING: Cognito parameters not found in Parameter Store (${SSM_PREFIX}/*)"
  echo "To enable authentication, create these SSM parameters:"
  echo "  - ${SSM_PREFIX}/COGNITO_USER_POOL_ID"
  echo "  - ${SSM_PREFIX}/COGNITO_CLIENT_ID"
  echo "  - ${SSM_PREFIX}/COGNITO_CLIENT_SECRET"
fi

# Load image.env from CodeBuild
if [ -f image.env ]; then
  echo "Loading image.env..."
  # shellcheck disable=SC1091
  set -a
  source ./image.env
  set +a
  echo "APP_IMAGE: ${APP_IMAGE:-not set}"
fi

# Login to ECR
if [ -n "${APP_IMAGE:-}" ]; then
  ACCOUNT_ID=$(echo "$APP_IMAGE" | cut -d'.' -f1)
  ECR_REGISTRY="${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"
  
  echo "Logging in to Amazon ECR ($ECR_REGISTRY)..."
  aws ecr get-login-password --region "$REGION" | docker login \
    --username AWS \
    --password-stdin "$ECR_REGISTRY"
fi

# Ensure docker compose is available
if docker compose version >/dev/null 2>&1; then
  COMPOSE_CMD="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE_CMD="docker-compose"
else
  echo "Installing docker-compose..."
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
  COMPOSE_CMD="docker-compose"
fi

# Export variables for docker-compose
set -a
[ -f .env ] && source .env
set +a

echo "Stopping existing containers..."
$COMPOSE_CMD down || true

echo "Pulling latest images..."
$COMPOSE_CMD pull || true

echo "Starting application..."
$COMPOSE_CMD up -d --remove-orphans

echo "Waiting for services to start..."
sleep 5

echo "Container status:"
$COMPOSE_CMD ps

echo ""
echo "=== Deployment completed successfully ==="
echo "App should be available at http://localhost:8000"
echo "Login page: http://localhost:8000/login"

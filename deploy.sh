#!/bin/bash
set -euo pipefail

APP_DIR="/opt/expert-agent"
cd "$APP_DIR"

echo "=== Expert-Agent Deployment ==="
echo "Working directory: $APP_DIR"

REGION="${AWS_DEFAULT_REGION:-ap-south-1}"

# =============================================================
# Setup IAM Policies (Bedrock, SSM, ECR, CloudWatch)
# =============================================================
setup_iam_policies() {
  echo "Setting up IAM policies for EC2 instance role..."
  
  # Get the instance role name from instance metadata
  TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null || echo "")
  if [ -n "$TOKEN" ]; then
    INSTANCE_PROFILE=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/iam/security-credentials/ 2>/dev/null || echo "")
  else
    INSTANCE_PROFILE=$(curl -s http://169.254.169.254/latest/meta-data/iam/security-credentials/ 2>/dev/null || echo "")
  fi
  
  if [ -z "$INSTANCE_PROFILE" ]; then
    echo "WARNING: Could not detect IAM role. Skipping IAM policy setup."
    return 0
  fi
  
  ROLE_NAME="$INSTANCE_PROFILE"
  ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text 2>/dev/null || echo "")
  
  if [ -z "$ACCOUNT_ID" ]; then
    echo "WARNING: Could not get AWS account ID. Skipping IAM policy setup."
    return 0
  fi
  
  echo "Detected role: $ROLE_NAME, Account: $ACCOUNT_ID"
  
  # Add Bedrock permissions
  echo "  - Adding Bedrock permissions..."
  aws iam put-role-policy \
    --role-name "$ROLE_NAME" \
    --policy-name BedrockInvokeAccess \
    --policy-document '{
      "Version": "2012-10-17",
      "Statement": [{
        "Effect": "Allow",
        "Action": [
          "bedrock:InvokeModel",
          "bedrock:InvokeModelWithResponseStream"
        ],
        "Resource": "*"
      }]
    }' 2>/dev/null || echo "    (Bedrock policy may already exist or no permission)"
  
  # Add SSM Parameter Store permissions
  echo "  - Adding SSM Parameter Store permissions..."
  aws iam put-role-policy \
    --role-name "$ROLE_NAME" \
    --policy-name SSMParameterAccess \
    --policy-document "{
      \"Version\": \"2012-10-17\",
      \"Statement\": [{
        \"Effect\": \"Allow\",
        \"Action\": [
          \"ssm:GetParameter\",
          \"ssm:GetParameters\",
          \"ssm:GetParametersByPath\"
        ],
        \"Resource\": [
          \"arn:aws:ssm:${REGION}:${ACCOUNT_ID}:parameter/wdts-expert-agent/*\"
        ]
      }]
    }" 2>/dev/null || echo "    (SSM policy may already exist or no permission)"
  
  # Add ECR permissions
  echo "  - Adding ECR permissions..."
  aws iam put-role-policy \
    --role-name "$ROLE_NAME" \
    --policy-name ECRAccess \
    --policy-document "{
      \"Version\": \"2012-10-17\",
      \"Statement\": [
        {
          \"Effect\": \"Allow\",
          \"Action\": \"ecr:GetAuthorizationToken\",
          \"Resource\": \"*\"
        },
        {
          \"Effect\": \"Allow\",
          \"Action\": [
            \"ecr:BatchCheckLayerAvailability\",
            \"ecr:GetDownloadUrlForLayer\",
            \"ecr:BatchGetImage\"
          ],
          \"Resource\": \"arn:aws:ecr:${REGION}:${ACCOUNT_ID}:repository/expert-agent-app\"
        }
      ]
    }" 2>/dev/null || echo "    (ECR policy may already exist or no permission)"
  
  # Add CloudWatch Logs permissions
  echo "  - Adding CloudWatch Logs permissions..."
  aws iam put-role-policy \
    --role-name "$ROLE_NAME" \
    --policy-name CloudWatchLogsAccess \
    --policy-document "{
      \"Version\": \"2012-10-17\",
      \"Statement\": [{
        \"Effect\": \"Allow\",
        \"Action\": [
          \"logs:CreateLogGroup\",
          \"logs:CreateLogStream\",
          \"logs:PutLogEvents\",
          \"logs:DescribeLogStreams\"
        ],
        \"Resource\": \"arn:aws:logs:${REGION}:${ACCOUNT_ID}:log-group:/expert-agent/*\"
      }]
    }" 2>/dev/null || echo "    (CloudWatch policy may already exist or no permission)"
  
  echo "IAM policy setup complete."
}

# Run IAM setup (errors are non-fatal)
setup_iam_policies || echo "WARNING: IAM policy setup had issues. You may need to add policies manually."

# Create .env if it doesn't exist
if [ ! -f .env ]; then
  echo "Creating .env file..."
  touch .env
fi

# Fetch Cognito configuration from AWS Parameter Store
echo "Fetching Cognito configuration from Parameter Store..."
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

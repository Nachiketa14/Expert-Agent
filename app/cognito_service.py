"""
AWS Cognito Service for user authentication.
Handles signup, email verification, and signin.
Configuration is loaded from environment variables (populated by deploy.sh from SSM).
"""

import base64
import hashlib
import hmac
import os
from typing import Dict, Optional, Tuple

import boto3
from botocore.exceptions import ClientError


class CognitoService:
    """Service for interacting with AWS Cognito."""

    def __init__(self):
        self.user_pool_id = (os.getenv("COGNITO_USER_POOL_ID") or "").strip()
        self.client_id = (os.getenv("COGNITO_CLIENT_ID") or "").strip()
        self.client_secret = (os.getenv("COGNITO_CLIENT_SECRET") or "").strip()
        self.region = (os.getenv("COGNITO_REGION") or "ap-south-1").strip()

        if not all([self.user_pool_id, self.client_id]):
            raise ValueError(
                "Cognito configuration missing. "
                "Run deploy.sh to fetch from Parameter Store, or set COGNITO_USER_POOL_ID and COGNITO_CLIENT_ID in .env"
            )

        self.client = boto3.client(
            "cognito-idp",
            region_name=self.region,
        )
        
        print(f"[Cognito] Pool: {self.user_pool_id}, Client: {self.client_id[:8]}..., Secret configured: {bool(self.client_secret)}")

    def _get_secret_hash(self, username: str) -> Optional[str]:
        """Calculate secret hash for Cognito API calls."""
        if not self.client_secret:
            return None
        
        message = username + self.client_id
        dig = hmac.new(
            self.client_secret.encode("utf-8"),
            msg=message.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).digest()
        return base64.b64encode(dig).decode()

    def sign_up(
        self, username: str, password: str, email: str, name: str
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Register a new user with Cognito.
        
        Returns:
            Tuple of (success, message, user_sub)
        """
        try:
            params = {
                "ClientId": self.client_id,
                "Username": username,
                "Password": password,
                "UserAttributes": [
                    {"Name": "email", "Value": email},
                    {"Name": "name", "Value": name},
                ],
            }

            secret_hash = self._get_secret_hash(username)
            if secret_hash:
                params["SecretHash"] = secret_hash

            response = self.client.sign_up(**params)
            
            user_sub = response.get("UserSub")
            
            if response.get("UserConfirmed"):
                return True, "Registration successful. You can now sign in.", user_sub
            else:
                return True, "Registration successful. Please check your email for verification code.", user_sub

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            
            print(f"[Cognito SignUp Error] Code: {error_code}, Message: {error_message}")

            if error_code == "UsernameExistsException":
                return False, "Username already exists. Please choose a different username.", None
            elif error_code == "InvalidPasswordException":
                return False, "Password must be at least 8 characters with uppercase, lowercase, number, and special character.", None
            elif error_code == "InvalidParameterException":
                if "email" in error_message.lower():
                    return False, "Invalid email address format.", None
                return False, "Invalid input. Please check your details and try again.", None
            else:
                return False, "Registration failed. Please try again or contact support.", None

        except Exception as e:
            print(f"[Cognito SignUp Exception] {str(e)}")
            return False, "Registration failed. Please try again later.", None

    def confirm_sign_up(self, username: str, confirmation_code: str) -> Tuple[bool, str]:
        """
        Confirm user registration with verification code.
        
        Returns:
            Tuple of (success, message)
        """
        try:
            params = {
                "ClientId": self.client_id,
                "Username": username,
                "ConfirmationCode": confirmation_code,
            }

            secret_hash = self._get_secret_hash(username)
            if secret_hash:
                params["SecretHash"] = secret_hash

            self.client.confirm_sign_up(**params)
            return True, "Email verified successfully. You can now sign in."

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]

            if error_code == "CodeMismatchException":
                return False, "Invalid verification code. Please try again."
            elif error_code == "ExpiredCodeException":
                return False, "Verification code has expired. Please request a new one."
            elif error_code == "UserNotFoundException":
                return False, "User not found."
            else:
                return False, f"Verification failed: {error_message}"

        except Exception as e:
            return False, f"Verification failed: {str(e)}"

    def resend_confirmation_code(self, username: str) -> Tuple[bool, str]:
        """
        Resend the confirmation code to user's email.
        
        Returns:
            Tuple of (success, message)
        """
        try:
            params = {
                "ClientId": self.client_id,
                "Username": username,
            }

            secret_hash = self._get_secret_hash(username)
            if secret_hash:
                params["SecretHash"] = secret_hash

            self.client.resend_confirmation_code(**params)
            return True, "Verification code sent to your email."

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]

            if error_code == "UserNotFoundException":
                return False, "User not found."
            elif error_code == "LimitExceededException":
                return False, "Too many requests. Please try again later."
            else:
                return False, f"Failed to resend code: {error_message}"

        except Exception as e:
            return False, f"Failed to resend code: {str(e)}"

    def sign_in(self, username: str, password: str) -> Tuple[bool, str, Optional[Dict]]:
        """
        Authenticate user with Cognito.
        
        Returns:
            Tuple of (success, message, user_info)
            user_info contains: email, name, sub (if successful)
        """
        try:
            params = {
                "ClientId": self.client_id,
                "AuthFlow": "USER_PASSWORD_AUTH",
                "AuthParameters": {
                    "USERNAME": username,
                    "PASSWORD": password,
                },
            }

            secret_hash = self._get_secret_hash(username)
            if secret_hash:
                params["AuthParameters"]["SECRET_HASH"] = secret_hash

            response = self.client.initiate_auth(**params)

            if "ChallengeName" in response:
                challenge = response["ChallengeName"]
                if challenge == "NEW_PASSWORD_REQUIRED":
                    return False, "Password change required. Please contact admin.", None
                else:
                    return False, f"Authentication challenge: {challenge}", None

            access_token = response["AuthenticationResult"]["AccessToken"]
            user_response = self.client.get_user(AccessToken=access_token)

            user_info = {"sub": None, "email": None, "name": None}
            for attr in user_response.get("UserAttributes", []):
                if attr["Name"] == "sub":
                    user_info["sub"] = attr["Value"]
                elif attr["Name"] == "email":
                    user_info["email"] = attr["Value"]
                elif attr["Name"] == "name":
                    user_info["name"] = attr["Value"]

            user_info["username"] = user_response.get("Username", username)

            return True, "Sign in successful.", user_info

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]

            if error_code == "NotAuthorizedException":
                return False, "Incorrect username or password.", None
            elif error_code == "UserNotFoundException":
                return False, "User not found.", None
            elif error_code == "UserNotConfirmedException":
                return False, "Email not verified. Please check your email for verification code.", None
            elif error_code == "PasswordResetRequiredException":
                return False, "Password reset required. Please contact admin.", None
            else:
                return False, f"Sign in failed: {error_message}", None

        except Exception as e:
            return False, f"Sign in failed: {str(e)}", None

    def forgot_password(self, username: str) -> Tuple[bool, str]:
        """
        Initiate forgot password flow.
        
        Returns:
            Tuple of (success, message)
        """
        try:
            params = {
                "ClientId": self.client_id,
                "Username": username,
            }

            secret_hash = self._get_secret_hash(username)
            if secret_hash:
                params["SecretHash"] = secret_hash

            self.client.forgot_password(**params)
            return True, "Password reset code sent to your email."

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]

            if error_code == "UserNotFoundException":
                return False, "User not found."
            elif error_code == "LimitExceededException":
                return False, "Too many requests. Please try again later."
            else:
                return False, f"Failed to initiate password reset: {error_message}"

        except Exception as e:
            return False, f"Failed to initiate password reset: {str(e)}"

    def confirm_forgot_password(
        self, username: str, confirmation_code: str, new_password: str
    ) -> Tuple[bool, str]:
        """
        Confirm password reset with code.
        
        Returns:
            Tuple of (success, message)
        """
        try:
            params = {
                "ClientId": self.client_id,
                "Username": username,
                "ConfirmationCode": confirmation_code,
                "Password": new_password,
            }

            secret_hash = self._get_secret_hash(username)
            if secret_hash:
                params["SecretHash"] = secret_hash

            self.client.confirm_forgot_password(**params)
            return True, "Password reset successful. You can now sign in with your new password."

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]

            if error_code == "CodeMismatchException":
                return False, "Invalid verification code."
            elif error_code == "ExpiredCodeException":
                return False, "Verification code has expired."
            elif error_code == "InvalidPasswordException":
                return False, f"Password does not meet requirements: {error_message}"
            else:
                return False, f"Password reset failed: {error_message}"

        except Exception as e:
            return False, f"Password reset failed: {str(e)}"


_cognito_service: Optional[CognitoService] = None


def get_cognito_service() -> CognitoService:
    """Get or create the Cognito service singleton."""
    global _cognito_service
    if _cognito_service is None:
        _cognito_service = CognitoService()
    return _cognito_service


def is_cognito_configured() -> bool:
    """Check if Cognito environment variables are configured."""
    return bool(
        os.getenv("COGNITO_USER_POOL_ID", "").strip() and 
        os.getenv("COGNITO_CLIENT_ID", "").strip()
    )

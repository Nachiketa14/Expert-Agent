from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIST_DIR = ROOT_DIR / "frontend" / "dist"
FRONTEND_INDEX_FILE = FRONTEND_DIST_DIR / "index.html"
ENV_FILE = ROOT_DIR / ".env"


def _load_local_env_file() -> None:
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ[key] = value


@dataclass(frozen=True)
class RuntimeSettings:
    app_version: str = "1.0"
    feedback_form_url: str = "https://wdtablesystems.atlassian.net/servicedesk/customer/portal/85/group/142/create/476"
    feedback_service_desk_id: str = "85"
    feedback_request_type_id: str = "476"
    openai_api_key: str = ""  # kept for backward compatibility and audio transcription
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "ap-south-1"
    twilio_auth_token: str = ""
    twilio_account_sid: str = ""
    twilio_account_auth_token: str = ""
    twilio_whatsapp_from: str = "whatsapp:+14155238886"
    teams_relay_url: str = ""
    teams_webhook_secret: str = ""
    entra_tenant_id: str = ""
    entra_client_id: str = ""
    entra_authority: str = ""
    entra_api_audience: str = ""
    entra_api_scope: str = ""
    jira_base_url: str = ""
    jira_cloud_id: str = ""
    jira_email: str = ""
    jira_api_token: str = ""
    jira_customer_field_id: str = ""
    confluence_base_url: str = ""
    confluence_cloud_id: str = ""
    confluence_email: str = ""
    confluence_api_token: str = ""
    whatsapp_history_limit: int = 18
    frontend_dist_dir: Path = FRONTEND_DIST_DIR
    frontend_index_file: Path = FRONTEND_INDEX_FILE

    @property
    def frontend_available(self) -> bool:
        return self.frontend_index_file.exists()

    @property
    def entra_enabled(self) -> bool:
        return bool(self.entra_tenant_id and self.entra_client_id and self.entra_api_audience)

    def public_runtime(self) -> dict[str, object]:
        return {
            "app_version": self.app_version,
            "feedback_form_url": self.feedback_form_url,
            "feedback_service_desk_id": self.feedback_service_desk_id,
            "feedback_request_type_id": self.feedback_request_type_id,
            "frontend_mode": "static_bundle" if self.frontend_available else "frontend_dev_server_required",
            "frontend_available": self.frontend_available,
            "server_credentials": {
                "aws_bedrock": bool(self.aws_access_key_id and self.aws_secret_access_key),
                "openai": bool(self.openai_api_key),  # kept for audio transcription
                "twilio": bool(self.twilio_account_sid and self.twilio_account_auth_token),
                "teams": bool(self.teams_relay_url),
                "jira": bool(self.jira_base_url and self.jira_email and self.jira_api_token),
                "confluence": bool(self.confluence_base_url and self.confluence_email and self.confluence_api_token),
            },
            "identity": {
                "enabled": self.entra_enabled,
                "provider": "microsoft_entra_id" if self.entra_enabled else "local_operator",
                "entra": {
                    "tenant_id": self.entra_tenant_id,
                    "client_id": self.entra_client_id,
                    "authority": self.entra_authority,
                    "audience": self.entra_api_audience,
                    "scope": self.entra_api_scope,
                },
            },
            "whatsapp_history_limit": self.whatsapp_history_limit,
        }


def load_runtime_settings() -> RuntimeSettings:
    _load_local_env_file()
    twilio_auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
    entra_tenant_id = os.getenv("ENTRA_TENANT_ID", "").strip()
    entra_client_id = os.getenv("ENTRA_CLIENT_ID", "").strip()
    default_authority = f"https://login.microsoftonline.com/{entra_tenant_id}" if entra_tenant_id else ""
    default_audience = f"api://{entra_client_id}" if entra_client_id else ""
    return RuntimeSettings(
        app_version=os.getenv("APP_VERSION", "1.0").strip() or "1.0",
        feedback_form_url=os.getenv("FEEDBACK_FORM_URL", "https://wdtablesystems.atlassian.net/servicedesk/customer/portal/85/group/142/create/476").strip(),
        feedback_service_desk_id=os.getenv("FEEDBACK_SERVICE_DESK_ID", "85").strip() or "85",
        feedback_request_type_id=os.getenv("FEEDBACK_REQUEST_TYPE_ID", "476").strip() or "476",
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", ""),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", ""),
        aws_region=os.getenv("AWS_REGION", "ap-south-1"),
        twilio_auth_token=twilio_auth_token,
        twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", ""),
        twilio_account_auth_token=os.getenv("TWILIO_ACCOUNT_AUTH_TOKEN", twilio_auth_token),
        twilio_whatsapp_from=os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886"),
        teams_relay_url=os.getenv("TEAMS_RELAY_URL", "").strip(),
        teams_webhook_secret=os.getenv("TEAMS_WEBHOOK_SECRET", "").strip(),
        entra_tenant_id=entra_tenant_id,
        entra_client_id=entra_client_id,
        entra_authority=os.getenv("ENTRA_AUTHORITY", default_authority).strip(),
        entra_api_audience=os.getenv("ENTRA_API_AUDIENCE", default_audience).strip(),
        entra_api_scope=os.getenv("ENTRA_API_SCOPE", f"{default_audience}/access_as_user" if default_audience else "").strip(),
        jira_base_url=os.getenv("JIRA_BASE_URL", ""),
        jira_cloud_id=os.getenv("JIRA_CLOUD_ID", ""),
        jira_email=os.getenv("JIRA_EMAIL", ""),
        jira_api_token=os.getenv("JIRA_API_TOKEN", ""),
        jira_customer_field_id=os.getenv("JIRA_CUSTOMER_FIELD_ID", ""),
        confluence_base_url=os.getenv("CONFLUENCE_BASE_URL", ""),
        confluence_cloud_id=os.getenv("CONFLUENCE_CLOUD_ID", ""),
        confluence_email=os.getenv("CONFLUENCE_EMAIL", ""),
        confluence_api_token=os.getenv("CONFLUENCE_API_TOKEN", ""),
        whatsapp_history_limit=int(os.getenv("WHATSAPP_HISTORY_LIMIT", "18")),
    )


settings = load_runtime_settings()

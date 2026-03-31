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
    openai_api_key: str = ""
    twilio_auth_token: str = ""
    twilio_account_sid: str = ""
    twilio_account_auth_token: str = ""
    twilio_whatsapp_from: str = "whatsapp:+14155238886"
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

    def public_runtime(self) -> dict[str, object]:
        return {
            "frontend_mode": "static_bundle" if self.frontend_available else "frontend_dev_server_required",
            "frontend_available": self.frontend_available,
            "server_credentials": {
                "openai": bool(self.openai_api_key),
                "twilio": bool(self.twilio_account_sid and self.twilio_account_auth_token),
                "jira": bool(self.jira_base_url and self.jira_email and self.jira_api_token),
                "confluence": bool(self.confluence_base_url and self.confluence_email and self.confluence_api_token),
            },
            "whatsapp_history_limit": self.whatsapp_history_limit,
        }


def load_runtime_settings() -> RuntimeSettings:
    _load_local_env_file()
    twilio_auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
    return RuntimeSettings(
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        twilio_auth_token=twilio_auth_token,
        twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", ""),
        twilio_account_auth_token=os.getenv("TWILIO_ACCOUNT_AUTH_TOKEN", twilio_auth_token),
        twilio_whatsapp_from=os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886"),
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

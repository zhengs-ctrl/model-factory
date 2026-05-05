"""运行时 LLM 配置解析"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.config import settings
from app.models.system_llm_config import SystemLlmConfig

PROVIDER_DEFAULTS = {
    "zhipu": {
        "model": "glm-5.1",
        "base_url": "https://open.bigmodel.cn/api/paas/v4/",
    },
    "autodl": {
        "model": "GLM-5.1",
        "base_url": "https://www.autodl.art/api/v1/",
    },
}
PLACEHOLDER_KEYS = {
    "your-zhipu-api-key",
    "your-llm-api-key",
    "<your-key>",
    "changeme",
    "none",
    "null",
}


@dataclass
class RuntimeLlmConfig:
    provider: str
    api_key: str
    model: str
    base_url: str
    source: str = "environment"
    updated_at: datetime | None = None

    @property
    def enabled(self) -> bool:
        key = (self.api_key or "").strip()
        if not key:
            return False
        return key.lower() not in PLACEHOLDER_KEYS


def mask_api_key(api_key: str) -> str:
    key = (api_key or "").strip()
    if not key:
        return ""
    if len(key) <= 8:
        return "*" * len(key)
    return f"{key[:4]}{'*' * max(len(key) - 8, 4)}{key[-4:]}"


def provider_defaults(provider: str) -> dict[str, str]:
    return PROVIDER_DEFAULTS.get((provider or "").strip().lower(), {})


def normalize_provider(provider: str) -> str:
    value = (provider or "").strip().lower()
    if value in {"zhipu", "autodl", "custom"}:
        return value
    raise ValueError("仅支持 zhipu / autodl / custom 三种供应商")


def _env_runtime_config() -> RuntimeLlmConfig:
    return RuntimeLlmConfig(
        provider=settings.LLM_PROVIDER_EFFECTIVE,
        api_key=settings.LLM_API_KEY_EFFECTIVE,
        model=settings.LLM_MODEL_EFFECTIVE,
        base_url=settings.LLM_BASE_URL_EFFECTIVE,
        source="environment",
        updated_at=None,
    )


def get_stored_llm_config(db: Session) -> SystemLlmConfig | None:
    return (
        db.query(SystemLlmConfig)
        .order_by(SystemLlmConfig.updated_at.desc(), SystemLlmConfig.id.desc())
        .first()
    )


def get_runtime_llm_config(db: Session) -> RuntimeLlmConfig:
    stored = get_stored_llm_config(db)
    if stored:
        return RuntimeLlmConfig(
            provider=(stored.provider or "").strip() or "disabled",
            api_key=(stored.api_key or "").strip(),
            model=(stored.model or "").strip(),
            base_url=(stored.base_url or "").strip(),
            source="database",
            updated_at=stored.updated_at,
        )
    return _env_runtime_config()

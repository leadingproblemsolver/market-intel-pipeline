from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="",
        case_sensitive=False,
        extra="ignore",
    )

    mip_database_path: Path = Path("data/evidence.db")
    mip_export_dir: Path = Path("exports")

    apify_token: str | None = None
    apify_actor_id: str | None = None
    apify_query_field: str = "searchQueries"
    apify_limit_field: str = "maxItems"
    apify_input_template_json: str = "{}"
    apify_max_attempts: int = 3

    reddit_client_id: str | None = None
    reddit_client_secret: str | None = None
    reddit_user_agent: str = "market-intelligence-pipeline/1.0"

    @field_validator("apify_max_attempts")
    @classmethod
    def attempts_are_bounded(cls, value: int) -> int:
        if not 1 <= value <= 6:
            raise ValueError("APIFY_MAX_ATTEMPTS must be within 1..6")
        return value

    def apify_input_template(self) -> dict[str, Any]:
        payload = json.loads(self.apify_input_template_json or "{}")
        if not isinstance(payload, dict):
            raise ValueError("APIFY_INPUT_TEMPLATE_JSON must decode to an object")
        return payload


settings = Settings()

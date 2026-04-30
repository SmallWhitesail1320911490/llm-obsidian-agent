from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    ark_api_key: str = Field(default="", alias="ARK_API_KEY")
    ark_base_url: str = Field(default="https://ark.cn-beijing.volces.com/api/coding/v3", alias="ARK_BASE_URL")
    ark_model: str = Field(default="ark-code-latest", alias="ARK_MODEL")
    obsidian_vault_path: Path = Field(default=Path(r"D:\Documents\Obsidian Vault"), alias="OBSIDIAN_VAULT_PATH")
    database_path: Path = Field(default=Path("data/app.db"), alias="DATABASE_PATH")
    managed_folder: str = Field(default="LLM学习体系", alias="OBSIDIAN_MANAGED_FOLDER")
    chat_history_limit: int = Field(default=12, alias="CHAT_HISTORY_LIMIT")
    config_file_path: Path = Field(default=Path(".env"), alias="CONFIG_FILE_PATH")


def redact_settings(settings: AppSettings) -> dict[str, Any]:
    return {
        "ark_configured": bool(has_real_ark_key(settings.ark_api_key) and settings.ark_model),
        "obsidian_configured": settings.obsidian_vault_path.exists() and settings.obsidian_vault_path.is_dir(),
        "obsidian_vault_path": str(settings.obsidian_vault_path),
        "ark_model": settings.ark_model,
        "ark_base_url": settings.ark_base_url,
        "managed_folder": settings.managed_folder,
        "chat_history_limit": settings.chat_history_limit,
    }


def has_real_ark_key(value: str) -> bool:
    key = value.strip()
    return bool(key and not key.startswith("replace-with-"))


def save_settings_env(settings: AppSettings, ark_api_key: str | None) -> None:
    key = ark_api_key if ark_api_key is not None else settings.ark_api_key
    lines = [
        f"ARK_API_KEY={key}",
        f"ARK_BASE_URL={settings.ark_base_url}",
        f"ARK_MODEL={settings.ark_model}",
        f"OBSIDIAN_VAULT_PATH={settings.obsidian_vault_path}",
        f"OBSIDIAN_MANAGED_FOLDER={settings.managed_folder}",
        f"DATABASE_PATH={settings.database_path}",
        f"CHAT_HISTORY_LIMIT={settings.chat_history_limit}",
    ]
    settings.config_file_path.parent.mkdir(parents=True, exist_ok=True)
    settings.config_file_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

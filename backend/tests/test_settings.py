from pathlib import Path

from app.settings import AppSettings, redact_settings, save_settings_env


def test_settings_report_readiness_without_leaking_secret(tmp_path: Path) -> None:
    settings = AppSettings(
        ark_api_key="ark-secret-value",
        ark_model="ep-20260409142339-4gkqr",
        obsidian_vault_path=tmp_path,
    )

    report = redact_settings(settings)

    assert report == {
        "ark_configured": True,
        "obsidian_configured": True,
        "obsidian_vault_path": str(tmp_path),
        "ark_model": "ep-20260409142339-4gkqr",
        "ark_base_url": "https://ark.cn-beijing.volces.com/api/coding/v3",
        "managed_folder": "LLM学习体系",
        "chat_history_limit": 12,
    }
    assert "ark-secret-value" not in str(report)


def test_settings_report_marks_missing_vault_path() -> None:
    settings = AppSettings(
        ark_api_key="",
        ark_model="",
        obsidian_vault_path=Path("Z:/definitely/missing/vault"),
    )

    report = redact_settings(settings)

    assert report["ark_configured"] is False
    assert report["obsidian_configured"] is False


def test_settings_defaults_use_coding_plan_endpoint() -> None:
    settings = AppSettings()

    assert settings.ark_base_url == "https://ark.cn-beijing.volces.com/api/coding/v3"
    assert settings.ark_model == "ark-code-latest"
    assert settings.managed_folder == "LLM学习体系"


def test_settings_report_treats_placeholder_key_as_unconfigured(tmp_path: Path) -> None:
    settings = AppSettings(
        ark_api_key="replace-with-your-rotated-ark-key",
        ark_model="ep-20260409142339-4gkqr",
        obsidian_vault_path=tmp_path,
    )

    report = redact_settings(settings)

    assert report["ark_configured"] is False


def test_save_settings_env_preserves_existing_secret_when_key_is_omitted(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("ARK_API_KEY=secret-value\nARK_MODEL=old-model\n", encoding="utf-8")
    settings = AppSettings(
        ark_api_key="secret-value",
        ark_base_url="https://ark.cn-beijing.volces.com/api/coding/v3",
        ark_model="ark-code-latest",
        obsidian_vault_path=tmp_path,
        managed_folder="LLM学习体系",
        database_path=tmp_path / "app.db",
        chat_history_limit=8,
        config_file_path=env_file,
    )

    save_settings_env(settings, ark_api_key=None)

    content = env_file.read_text(encoding="utf-8")
    assert "ARK_API_KEY=secret-value" in content
    assert "ARK_MODEL=ark-code-latest" in content
    assert f"OBSIDIAN_VAULT_PATH={tmp_path}" in content
    assert "CHAT_HISTORY_LIMIT=8" in content

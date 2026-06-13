"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for the bot."""

    bot_token: str
    max_file_size_mb: int
    download_dir: Path
    log_level: str

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


def load_settings(env_file: str | Path | None = None) -> Settings:
    """Load settings from environment variables, optionally from a specific .env file."""
    load_dotenv(dotenv_path=env_file)

    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        raise RuntimeError(
            "BOT_TOKEN is not set. Copy .env.example to .env and fill in your bot token."
        )

    try:
        max_file_size_mb = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
    except ValueError as exc:
        raise RuntimeError("MAX_FILE_SIZE_MB must be an integer.") from exc

    download_dir = Path(os.getenv("DOWNLOAD_DIR", "./downloads"))
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()

    download_dir.mkdir(parents=True, exist_ok=True)

    return Settings(
        bot_token=bot_token,
        max_file_size_mb=max_file_size_mb,
        download_dir=download_dir,
        log_level=log_level,
    )

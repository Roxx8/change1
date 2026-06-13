# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository overview

The repository root is mostly a placeholder (`README.md` contains only `# change1`, plus an MIT `LICENSE` and a Node.js-flavored `.gitignore` left over from the initial scaffold). The actual codebase lives in `youtube_bot/`, a Python Telegram bot for downloading YouTube videos/audio.

## Setup and running (`youtube_bot/`)

```bash
cd youtube_bot
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in BOT_TOKEN
python main.py
```

Requires Python 3.11+ and `ffmpeg` on PATH (used by yt-dlp to merge video/audio and extract MP3).

There is no test suite, linter, or build step configured yet.

## Architecture

- **`config.py`** — `Settings` (frozen dataclass) + `load_settings()`, which reads `.env` via `python-dotenv`. No module-level singleton; `main()` calls `load_settings()` once and stores the result in `application.bot_data["settings"]` so handlers access it via `context.bot_data["settings"]`.
- **`downloader.py`** — async wrapper around yt-dlp. Sync `YoutubeDL.extract_info()` calls run via `asyncio.to_thread`. Defines `download_video()` (≤720p MP4, merged streams) and `download_audio()` (best audio → 192kbps MP3 via `FFmpegExtractAudio`). Each download uses a UUID-based `outtmpl` so `_find_output_file()` can locate the resulting file by glob after yt-dlp's postprocessing (needed because the file extension changes after MP3 conversion). Custom exceptions `VideoUnavailableError` / `DownloadTimeoutError` / `DownloaderError` are derived from yt-dlp's `DownloadError` message text via `_translate_error()`.
- **`utils.py`** — `extract_youtube_url()` / `is_valid_youtube_url()` (regex-based, supports youtube.com watch/shorts/embed/live and youtu.be), `format_size()`, `is_file_too_large()`.
- **`main.py`** — `python-telegram-bot` v21 async handlers:
  - `/start`, `/help` — static help text (pulls `max_file_size_mb` from `bot_data["settings"]`)
  - `handle_url` (any non-command text) — extracts a YouTube URL, stores it in `context.user_data` keyed by a short UUID token, and replies with an inline keyboard (`dl|video|<token>` / `dl|audio|<token>` callback data)
  - `handle_format_choice` (`CallbackQueryHandler`, pattern `^dl\|`) — pops the URL by token, edits the message to show progress, downloads via `downloader`, checks size against `MAX_FILE_SIZE_MB` (sends the source link instead if too large), sends the file via `send_video`/`send_audio`, then deletes the temp file in a `finally` block regardless of success/failure.

## Conventions

- Fully async; no blocking calls in handlers (blocking yt-dlp work goes through `asyncio.to_thread`).
- Type hints throughout (`from __future__ import annotations`).
- Logging via the standard `logging` module to both console and `bot.log` (configured once in `main.setup_logging`).
- No global mutable state — configuration and per-user state are threaded through `context.bot_data` / `context.user_data` rather than module-level globals.
- Downloaded files always get cleaned up (`finally` block), even on error.

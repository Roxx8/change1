# YouTube Downloader Telegram Bot

A Telegram bot that lets users send a YouTube link and receive the video
(up to 720p MP4) or audio-only (MP3, 192kbps) file in return.

## Features

- `/start` — welcome message with usage instructions
- `/help` — list of commands and supported formats
- Send any YouTube link to get an inline keyboard:
  - 🎬 Video (best quality ≤ 720p)
  - 🎵 Audio only (MP3, 192kbps)
- Handles invalid URLs, unavailable/age-restricted videos, oversized files
  (sends the original link instead of the file), and network timeouts
- Temporary downloaded files are always cleaned up, even on error

## Prerequisites

- **Python 3.11+**
- **ffmpeg** (required by yt-dlp to merge video/audio streams and extract MP3 audio)

### Installing ffmpeg

**Linux (Debian/Ubuntu):**

```bash
sudo apt update
sudo apt install ffmpeg
```

**macOS (via Homebrew):**

```bash
brew install ffmpeg
```

**Windows:**

1. Download a build from https://www.gyan.dev/ffmpeg/builds/ (or https://ffmpeg.org/download.html)
2. Extract the archive, e.g. to `C:\ffmpeg`
3. Add `C:\ffmpeg\bin` to your `PATH` environment variable
4. Verify with `ffmpeg -version` in a new terminal

## Setup

1. **Clone the repository and enter the project folder:**

   ```bash
   cd youtube_bot
   ```

2. **Create a virtual environment and install dependencies:**

   ```bash
   python -m venv venv
   source venv/bin/activate   # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Create your `.env` file from the example:**

   ```bash
   cp .env.example .env
   ```

4. **Get a Telegram Bot Token via @BotFather:**

   1. Open Telegram and search for [@BotFather](https://t.me/BotFather)
   2. Send `/newbot` and follow the prompts (choose a name and a username
      ending in `bot`)
   3. BotFather will reply with a token that looks like
      `123456789:AAH...`
   4. Copy this token into `.env` as `BOT_TOKEN`

5. **(Optional) Adjust other settings in `.env`:**

   - `MAX_FILE_SIZE_MB` — files larger than this are not sent through Telegram;
     the bot replies with the source link instead (Telegram bots can normally
     send files up to 50 MB)
   - `DOWNLOAD_DIR` — where temporary downloads are stored before being sent
   - `LOG_LEVEL` — `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL`

## Running the bot

```bash
python main.py
```

The bot will start polling for updates. Logs are written both to the
console and to `bot.log`. Send `/start` to your bot on Telegram to begin.

## Project structure

```
youtube_bot/
├── main.py          # Bot entry point, handlers
├── downloader.py    # yt-dlp wrapper
├── utils.py         # Helpers (URL validation, file size check)
├── config.py        # Settings via .env
├── .env.example
└── requirements.txt
```

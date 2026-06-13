"""Telegram bot entry point: command and message handlers."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from config import Settings, load_settings
from downloader import (
    DownloaderError,
    DownloadTimeoutError,
    VideoUnavailableError,
    download_audio,
    download_video,
)
from utils import extract_youtube_url, format_size, is_file_too_large

logger = logging.getLogger(__name__)

UPLOAD_TIMEOUT_SECONDS = 120


def setup_logging(log_level: str) -> None:
    level = getattr(logging, log_level, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("bot.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return
    await update.message.reply_text(
        "👋 Welcome to YouTube Downloader Bot!\n\n"
        "Send me a YouTube link and I'll let you download it as:\n"
        "🎬 Video (best quality up to 720p)\n"
        "🎵 Audio only (MP3, 192kbps)\n\n"
        "Type /help to see all available commands."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return
    settings: Settings = context.bot_data["settings"]
    await update.message.reply_text(
        "Available commands:\n"
        "/start - Show the welcome message\n"
        "/help - Show this help message\n\n"
        "How to use:\n"
        "1. Send a YouTube link (youtube.com or youtu.be)\n"
        "2. Choose 🎬 Video (MP4, ≤720p) or 🎵 Audio (MP3, 192kbps)\n"
        "3. Wait for the bot to download and send the file\n\n"
        f"Note: files larger than {settings.max_file_size_mb} MB cannot be sent "
        "through Telegram. In that case, you'll get the original link instead."
    )


async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if message is None or not message.text or context.user_data is None:
        return

    url = extract_youtube_url(message.text)
    if url is None:
        await message.reply_text(
            "⚠️ I couldn't find a valid YouTube link in your message.\n"
            "Please send a link like https://www.youtube.com/watch?v=... "
            "or https://youtu.be/..."
        )
        return

    token = uuid.uuid4().hex[:8]
    context.user_data[token] = url

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🎬 Video (≤720p)", callback_data=f"dl|video|{token}"),
                InlineKeyboardButton("🎵 Audio (MP3)", callback_data=f"dl|audio|{token}"),
            ]
        ]
    )
    await message.reply_text("What would you like to download?", reply_markup=keyboard)


async def handle_format_choice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None or query.message is None or context.user_data is None:
        return

    await query.answer()

    settings: Settings = context.bot_data["settings"]
    data = query.data or ""
    parts = data.split("|", 2)
    if len(parts) != 3:
        await query.edit_message_text("⚠️ This request is invalid. Please send the link again.")
        return

    _, fmt, token = parts
    url = context.user_data.pop(token, None)
    if not url:
        await query.edit_message_text("⚠️ This request has expired. Please send the link again.")
        return

    await query.edit_message_text("⏳ Downloading...")

    file_path: Path | None = None
    try:
        if fmt == "video":
            file_path = await download_video(url, settings.download_dir)
        else:
            file_path = await download_audio(url, settings.download_dir)

        if is_file_too_large(file_path, settings.max_file_size_bytes):
            file_size = format_size(file_path.stat().st_size)
            await query.edit_message_text(
                "⚠️ The file is too large to send through Telegram "
                f"({file_size} > {settings.max_file_size_mb} MB).\n\n"
                f"You can download it directly from the source:\n{url}"
            )
            return

        await query.edit_message_text("✅ Download complete. Uploading...")
        with file_path.open("rb") as media_file:
            if fmt == "video":
                await context.bot.send_video(
                    chat_id=query.message.chat_id,
                    video=media_file,
                    filename=file_path.name,
                    supports_streaming=True,
                    read_timeout=UPLOAD_TIMEOUT_SECONDS,
                    write_timeout=UPLOAD_TIMEOUT_SECONDS,
                )
            else:
                await context.bot.send_audio(
                    chat_id=query.message.chat_id,
                    audio=media_file,
                    filename=file_path.name,
                    read_timeout=UPLOAD_TIMEOUT_SECONDS,
                    write_timeout=UPLOAD_TIMEOUT_SECONDS,
                )
        await query.delete_message()

    except VideoUnavailableError:
        logger.warning("Video unavailable: %s", url)
        await query.edit_message_text(
            "❌ This video is unavailable, private, or age-restricted and cannot be downloaded."
        )
    except DownloadTimeoutError:
        logger.warning("Download timed out: %s", url)
        await query.edit_message_text("❌ The download timed out. Please try again later.")
    except DownloaderError as exc:
        logger.exception("Failed to download %s", url)
        await query.edit_message_text(f"❌ Failed to download the video: {exc}")
    except Exception:
        logger.exception("Unexpected error while processing %s", url)
        await query.edit_message_text("❌ An unexpected error occurred. Please try again later.")
    finally:
        if file_path is not None and file_path.exists():
            file_path.unlink(missing_ok=True)


def build_application(settings: Settings) -> Application:
    application = Application.builder().token(settings.bot_token).build()
    application.bot_data["settings"] = settings

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CallbackQueryHandler(handle_format_choice, pattern=r"^dl\|"))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))

    return application


def main() -> None:
    settings = load_settings()
    setup_logging(settings.log_level)

    application = build_application(settings)
    logger.info("Starting YouTube downloader bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()

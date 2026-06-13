"""Async wrapper around yt-dlp for downloading YouTube video and audio."""

from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path
from typing import Any

import yt_dlp

logger = logging.getLogger(__name__)

_PARTIAL_SUFFIXES = {".part", ".ytdl", ".tmp"}


class DownloaderError(Exception):
    """Base class for errors raised while downloading a video."""


class VideoUnavailableError(DownloaderError):
    """Raised when a video is unavailable, private, or age-restricted."""


class DownloadTimeoutError(DownloaderError):
    """Raised when a download fails because of a network timeout."""


_UNAVAILABLE_MARKERS = (
    "video unavailable",
    "private video",
    "sign in to confirm your age",
    "age-restricted",
    "this video is not available",
    "has been removed",
    "account associated with this video has been terminated",
)

_TIMEOUT_MARKERS = ("timed out", "timeout")


def _translate_error(exc: yt_dlp.utils.DownloadError) -> DownloaderError:
    message = str(exc).lower()
    if any(marker in message for marker in _UNAVAILABLE_MARKERS):
        return VideoUnavailableError(str(exc))
    if any(marker in message for marker in _TIMEOUT_MARKERS):
        return DownloadTimeoutError(str(exc))
    return DownloaderError(str(exc))


def _progress_hook(d: dict[str, Any]) -> None:
    status = d.get("status")
    if status == "downloading":
        logger.info(
            "Downloading %s: %s/%s (speed: %s)",
            d.get("filename"),
            d.get("downloaded_bytes"),
            d.get("total_bytes") or d.get("total_bytes_estimate"),
            d.get("speed"),
        )
    elif status == "finished":
        logger.info("Finished downloading, now post-processing: %s", d.get("filename"))
    elif status == "error":
        logger.error("yt-dlp reported an error while downloading %s", d.get("filename"))


def _find_output_file(download_dir: Path, file_id: str) -> Path:
    candidates = [
        path
        for path in download_dir.glob(f"{file_id}.*")
        if path.suffix.lower() not in _PARTIAL_SUFFIXES and path.is_file()
    ]
    if not candidates:
        raise DownloaderError("Download finished but the output file could not be found.")
    return max(candidates, key=lambda path: path.stat().st_size)


def _extract(url: str, download_dir: Path, file_id: str, ydl_opts: dict[str, Any]) -> Path:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            ydl.extract_info(url, download=True)
        except yt_dlp.utils.DownloadError as exc:
            raise _translate_error(exc) from exc

    return _find_output_file(download_dir, file_id)


async def download_video(url: str, download_dir: Path) -> Path:
    """Download the best available video stream (<=720p), merged with audio, as MP4."""
    file_id = uuid.uuid4().hex
    ydl_opts: dict[str, Any] = {
        "format": "bestvideo[height<=720]+bestaudio/best[height<=720]",
        "outtmpl": str(download_dir / f"{file_id}.%(ext)s"),
        "merge_output_format": "mp4",
        "retries": 3,
        "socket_timeout": 30,
        "progress_hooks": [_progress_hook],
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }
    return await asyncio.to_thread(_extract, url, download_dir, file_id, ydl_opts)


async def download_audio(url: str, download_dir: Path) -> Path:
    """Download the best available audio stream and convert it to a 192kbps MP3."""
    file_id = uuid.uuid4().hex
    ydl_opts: dict[str, Any] = {
        "format": "bestaudio/best",
        "outtmpl": str(download_dir / f"{file_id}.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
        "retries": 3,
        "socket_timeout": 30,
        "progress_hooks": [_progress_hook],
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }
    return await asyncio.to_thread(_extract, url, download_dir, file_id, ydl_opts)

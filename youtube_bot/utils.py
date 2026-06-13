"""Helper utilities: URL validation and file-size handling."""

from __future__ import annotations

import re
from pathlib import Path

_YOUTUBE_URL_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.|m\.)?"
    r"(?:youtube\.com/(?:watch\?v=|shorts/|embed/|live/)|youtu\.be/)"
    r"[\w-]{6,}(?:\S*)?",
    re.IGNORECASE,
)


def extract_youtube_url(text: str) -> str | None:
    """Return the first YouTube URL found in *text*, or None if there isn't one."""
    match = _YOUTUBE_URL_PATTERN.search(text)
    if not match:
        return None

    url = match.group(0)
    if not url.lower().startswith("http"):
        url = f"https://{url}"
    return url


def is_valid_youtube_url(url: str) -> bool:
    """Return True if *url* looks like a YouTube video/shorts/live URL."""
    return _YOUTUBE_URL_PATTERN.match(url) is not None


def format_size(num_bytes: float) -> str:
    """Format a byte count as a human-readable string, e.g. '12.3 MB'."""
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def is_file_too_large(file_path: Path, max_bytes: int) -> bool:
    """Return True if *file_path* exceeds *max_bytes*."""
    return file_path.stat().st_size > max_bytes

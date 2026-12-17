import math
import os
import re
from datetime import datetime
from pytz import timezone
from config import Config

QUALITY_RE = re.compile(r"\b(2160p|1440p|1080p|720p|540p|480p|360p|240p|4K)\b", re.IGNORECASE)


def humanbytes(size: int) -> str:
    if not size:
        return "0 B"
    power = 1024
    n = 0
    units = {0: "B", 1: "KB", 2: "MB", 3: "GB", 4: "TB"}
    val = float(size)
    while val >= power and n < 4:
        val /= power
        n += 1
    return f"{round(val, 2)} {units[n]}"


def convert(seconds: int) -> str:
    if not seconds or seconds <= 0:
        return "00:00"
    seconds = int(seconds) % (24 * 3600)
    hour = seconds // 3600
    seconds %= 3600
    minutes = seconds // 60
    seconds %= 60
    if hour > 0:
        return f"{hour:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def clean_filename(filename: str) -> str:
    if not filename:
        return ""
    stem, ext = os.path.splitext(filename)
    cleaned = re.sub(r"[._]+", " ", stem).strip()
    return f"{cleaned}{ext}" if ext else cleaned


def extract_quality(text: str) -> str:
    if not text:
        return ""
    match = QUALITY_RE.search(text)
    return match.group(1) if match else ""


async def send_log(bot, user):
    if not Config.LOG_CHANNEL:
        return
    try:
        curr = datetime.now(timezone("Asia/Kolkata"))
        date = curr.strftime("%d %B, %Y")
        time_str = curr.strftime("%I:%M:%S %p")
        await bot.send_message(
            Config.LOG_CHANNEL,
            f"<b>#NewUser</b>\n\n"
            f"<b>User:</b> {user.mention}\n"
            f"<b>ID:</b> <code>{user.id}</code>\n"
            f"<b>Date:</b> {date} | {time_str}",
        )
    except Exception:
        pass

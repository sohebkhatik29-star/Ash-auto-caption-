import html
import os
import re
from datetime import datetime
from pytz import timezone
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from config import Config

QUALITY_RE = re.compile(
    r"\b(2160p|1440p|1080p|720p|540p|480p|360p|240p|4K|HDRip|WEB-DL|WEBRip|BluRay|HEVC|x264|x265)\b",
    re.IGNORECASE,
)
LANG_RE = re.compile(
    r"\b(Hindi|English|Dual\s*Audio|Multi\s*Audio|Tamil|Telugu|Malayalam|Kannada|Bengali|Punjabi|Korean|Japanese|Sub|ESub)\b",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"\b(19\d{2}|20[0-3]\d)\b")
MD_LINK_RE = re.compile(r"^\[([^\]]+)\]\((https?://[^\s)]+|tg://[^\s)]+)\)$")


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
    matches = QUALITY_RE.findall(text)
    if not matches:
        return ""
    seen = []
    for m in matches:
        if m.lower() not in [s.lower() for s in seen]:
            seen.append(m)
    return " ".join(seen[:3])


def extract_language(text: str) -> str:
    if not text:
        return ""
    matches = LANG_RE.findall(text)
    if not matches:
        return ""
    seen = []
    for m in matches:
        if m.lower() not in [s.lower() for s in seen]:
            seen.append(m)
    return ", ".join(seen[:3])


def extract_year(text: str) -> str:
    if not text:
        return ""
    match = YEAR_RE.search(text)
    return match.group(1) if match else ""


def apply_word_filters(text: str, remove_words: list, replace_words: dict) -> str:
    if not text:
        return ""
    result = text
    for old_w, new_w in (replace_words or {}).items():
        if old_w:
            result = result.replace(old_w, new_w)
    for rem_w in (remove_words or []):
        if rem_w:
            result = result.replace(rem_w, "")
    lines = [re.sub(r" {2,}", " ", line).strip() for line in result.splitlines()]
    return "\n".join(line for line in lines if line != "").strip()


def parse_buttons(raw_text: str) -> list:
    rows = []
    for line in raw_text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        row = []
        for part in line.split("|"):
            part = part.strip()
            if not part:
                continue
            md_match = MD_LINK_RE.match(part)
            if md_match:
                btn_text, btn_url = md_match.group(1).strip(), md_match.group(2).strip()
            elif " - " in part:
                btn_text, btn_url = part.rsplit(" - ", 1)
                btn_text, btn_url = btn_text.strip(), btn_url.strip()
            elif "-" in part and ("http://" in part or "https://" in part or "tg://" in part):
                idx = part.find("http")
                if idx == -1:
                    idx = part.find("tg://")
                btn_text = part[:idx].rstrip(" -:").strip()
                btn_url = part[idx:].strip()
            else:
                continue
            if btn_text and (btn_url.startswith("http://") or btn_url.startswith("https://") or btn_url.startswith("tg://")):
                row.append({"text": btn_text[:64], "url": btn_url})
        if row:
            rows.append(row)
    return rows


def build_url_markup(buttons_data: list):
    if not buttons_data:
        return None
    keyboard = []
    for row in buttons_data:
        kb_row = []
        for btn in row:
            text = btn.get("text")
            url = btn.get("url")
            if text and url:
                kb_row.append(InlineKeyboardButton(text=text, url=url))
        if kb_row:
            keyboard.append(kb_row)
    return InlineKeyboardMarkup(keyboard) if keyboard else None


def _decorate_name(name: str, prefix: str, suffix: str) -> str:
    if not name:
        return ""
    pre = f"{prefix.strip()} " if prefix and prefix.strip() else ""
    suf = f" {suffix.strip()}" if suffix and suffix.strip() else ""
    return f"{pre}{name}{suf}".strip()


def render_channel_caption(channel_cfg: dict, meta: dict) -> str:
    remove_words = channel_cfg.get("remove_words") or []
    replace_words = channel_cfg.get("replace_words") or {}
    media_details_on = channel_cfg.get("media_details", True)
    caption_reversal = channel_cfg.get("caption_reversal", False)
    prefix = channel_cfg.get("prefix") or ""
    suffix = channel_cfg.get("suffix") or ""
    template = channel_cfg.get("caption")

    filtered_orig = apply_word_filters(meta["original_caption"], remove_words, replace_words)
    filtered_name = apply_word_filters(meta["file_name"], remove_words, replace_words)
    filtered_clean = apply_word_filters(meta["clean_name"], remove_words, replace_words)

    decorated_name = _decorate_name(filtered_name, prefix, suffix)
    decorated_clean = _decorate_name(filtered_clean, prefix, suffix)

    if template:
        rendered = template
        replacements = {
            "{file_name}": html.escape(decorated_name),
            "{filename}": html.escape(decorated_name),
            "{clean_name}": html.escape(decorated_clean),
            "{file_size}": html.escape(meta["file_size"]),
            "{filesize}": html.escape(meta["file_size"]),
            "{duration}": html.escape(meta["duration"]),
            "{quality}": html.escape(meta["quality"]),
            "{language}": html.escape(meta["language"]),
            "{year}": html.escape(meta["year"]),
            "{mime_type}": html.escape(meta["mime_type"]),
            "{caption}": html.escape(filtered_orig),
            "{original_caption}": html.escape(filtered_orig),
            "{channel_name}": html.escape(meta["channel_name"]),
        }
        for key, val in replacements.items():
            rendered = rendered.replace(key, val)
        body = rendered.strip()
    elif media_details_on:
        parts = [f"<b>📁 {html.escape(decorated_name)}</b>"]
        info_bits = [f"📦 <b>Size:</b> {html.escape(meta['file_size'])}"]
        if meta["duration"] != "00:00":
            info_bits.append(f"⏱ <b>Duration:</b> {html.escape(meta['duration'])}")
        if meta["quality"]:
            info_bits.append(f"🎬 <b>Quality:</b> {html.escape(meta['quality'])}")
        if meta["language"]:
            info_bits.append(f"🔊 <b>Audio:</b> {html.escape(meta['language'])}")
        parts.append(" | ".join(info_bits))
        body = "\n".join(parts)
    else:
        body = html.escape(filtered_orig)

    if caption_reversal and filtered_orig and "{caption}" not in (template or "") and "{original_caption}" not in (template or ""):
        escaped_orig = html.escape(filtered_orig)
        body = f"{escaped_orig}\n\n{body}".strip() if body else escaped_orig

    return body.strip()[:1024]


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

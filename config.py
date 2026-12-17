import os
import time


def _parse_bool(value: str, default: bool = True) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in ("true", "1", "yes", "on")


def _parse_int(value: str, default: int = 0) -> int:
    try:
        return int(value.strip())
    except (AttributeError, ValueError):
        return default


class Config(object):
    API_ID = _parse_int(os.environ.get("API_ID", "0"), 0)
    API_HASH = os.environ.get("API_HASH", "").strip()
    BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()

    DB_NAME = os.environ.get("DB_NAME", "AshAutoCaption").strip() or "AshAutoCaption"
    DB_URL = os.environ.get("DB_URL", "").strip()

    BOT_UPTIME = time.time()
    START_PIC = os.environ.get("START_PIC", "").strip() or "helper/banner.jpg"
    UPDATE_CHANNEL = os.environ.get("UPDATE_CHANNEL", "").strip()
    SUPPORT_GROUP = os.environ.get("SUPPORT_GROUP", "").strip()

    ADMIN = [
        int(x)
        for x in os.environ.get("ADMIN", "").split()
        if x.lstrip("-").isdigit()
    ]

    LOG_CHANNEL = _parse_int(os.environ.get("LOG_CHANNEL", "0"), 0)
    PORT = _parse_int(os.environ.get("PORT", "8080"), 8080)
    WEBHOOK = _parse_bool(os.environ.get("WEBHOOK", "True"), True)


class Txt(object):
    START_TXT = """<b><i>HEY, {mention}</i>

<i>I'M AN ADVANCED AUTOCAPTION BOT - SUPER EASY TO USE!</i>

➤ ADD ME TO YOUR CHANNEL
➤ MAKE ME AN ADMIN THERE
➤ THEN USE /channels IN MY PM TO CONNECT A CHANNEL

<i>THAT'S IT! AUTOCAPTION WILL BE ENABLED FOR YOUR CHANNEL.</i></b>

<blockquote><b>NOTE:</b> Make sure I'm an Admin in your chat <b>BEFORE</b> and <b>AFTER</b> connecting a channel.</blockquote>"""

    HELP_TXT = """<b><u>📖 Placeholders & Quick Guide</u></b>

<b>Available Placeholders:</b>
• <code>{file_name}</code> — Exact file name (with Prefix & Suffix)
• <code>{clean_name}</code> — Clean name without _ and .
• <code>{file_size}</code> — File size (MB / GB)
• <code>{duration}</code> — Video / Audio duration
• <code>{quality}</code> — Auto-detected quality (720p, 1080p, 4K)
• <code>{language}</code> — Auto-detected language (Hindi, Dual Audio, etc.)
• <code>{year}</code> — Auto-detected year
• <code>{caption}</code> — Original post caption
• <code>{channel_name}</code> — Channel title"""

    WORDS_TXT = """<b><u>📝 Text Settings Guide:</u></b>

With these options, you can fully customize the message text. Here's what each button does:

➤ <b>Remove Text:</b> Delete any word or line from the original caption/text.
  <i>➤ Example: Remove the word 'Telegram' from the message.</i>

➤ <b>Replace Text:</b> Change specific words or phrases in the message.
  <i>➤ Example: Replace 'Telegram' with 'WhatsApp'.</i>

<i>Use these features to clean, edit, or enhance captions, descriptions, or messages easily.</i>"""

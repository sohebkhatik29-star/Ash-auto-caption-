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
    START_PIC = os.environ.get("START_PIC", "").strip()
    DEFAULT_CAPTION = os.environ.get("DEFAULT_CAPTION", "").strip()

    ADMIN = [
        int(x)
        for x in os.environ.get("ADMIN", "").split()
        if x.lstrip("-").isdigit()
    ]

    LOG_CHANNEL = _parse_int(os.environ.get("LOG_CHANNEL", "0"), 0)
    PORT = _parse_int(os.environ.get("PORT", "8080"), 8080)
    WEBHOOK = _parse_bool(os.environ.get("WEBHOOK", "True"), True)


class Txt(object):
    START_TXT = """<b>Hello {mention} 👋</b>

Main ek <b>Channel Auto-Caption Bot</b> hoon.
Mujhe apne channel me <b>Admin</b> banao (<i>Edit Messages</i> permission ke saath) aur main har nayi post/file ka caption automatically aapke set kiye hue caption se edit kar dunga!

<b>Commands:</b>
• /set_caption — Global caption set karne ke liye
• /see_caption — Current caption dekhne ke liye
• /del_caption — Caption hatane ke liye
• /help — Placeholders aur channel-wise guide"""

    HELP_TXT = """<b><u>📝 AUTO CAPTION SETUP GUIDE</u></b>

<b>1. Global Caption Set Karein:</b>
• Command ke saath likhein:
  <code>/set_caption &lt;b&gt;{file_name}&lt;/b&gt;\nSize: {file_size}</code>
• Ya kisi formatted message par reply karke <code>/set_caption</code> bhejein.

<b>2. Channel-Specific Caption (Optional):</b>
• <code>/set_ch_caption -100xxxxxxxxxx Aapka Caption</code>
• <code>/del_ch_caption -100xxxxxxxxxx</code>
• <code>/channels</code> — Custom channels list dekhne ke liye

<b>3. Available Placeholders:</b>
• <code>{file_name}</code> — Original file name
• <code>{clean_name}</code> — Underscore/dot ke bina clean naam
• <code>{file_size}</code> — File size (MB/GB)
• <code>{duration}</code> — Video/Audio duration
• <code>{quality}</code> — Video quality (720p, 1080p, etc.)
• <code>{caption}</code> — File ka purana caption (agar ho)
• <code>{channel_name}</code> — Channel ka naam

<b>4. Channel Setup:</b>
Bot ko channel me <b>Admin</b> banayein aur <b>Edit Messages</b> permission zaroor dein."""

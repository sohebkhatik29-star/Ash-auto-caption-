import asyncio
import logging
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.errors import (
    ChatAdminRequired,
    ChannelInvalid,
    FloodWait,
    MessageIdInvalid,
    MessageNotModified,
    RPCError,
)
from pyrogram.types import Message

from config import Config
from helper.database import db
from helper.utils import clean_filename, convert, extract_quality, humanbytes

logger = logging.getLogger(__name__)


def _extract_media_meta(message: Message) -> dict:
    file_name = ""
    file_size = 0
    duration = 0
    mime_type = ""

    if message.document:
        file_name = message.document.file_name or "Document"
        file_size = message.document.file_size or 0
        mime_type = message.document.mime_type or "application/octet-stream"
    elif message.video:
        file_name = message.video.file_name or "Video.mp4"
        file_size = message.video.file_size or 0
        duration = message.video.duration or 0
        mime_type = message.video.mime_type or "video/mp4"
    elif message.audio:
        file_name = message.audio.file_name or message.audio.title or "Audio.mp3"
        file_size = message.audio.file_size or 0
        duration = message.audio.duration or 0
        mime_type = message.audio.mime_type or "audio/mpeg"
    elif message.animation:
        file_name = message.animation.file_name or "Animation.mp4"
        file_size = message.animation.file_size or 0
        duration = message.animation.duration or 0
        mime_type = message.animation.mime_type or "video/mp4"
    elif message.photo:
        file_name = "Photo.jpg"
        file_size = message.photo.file_size or 0
        mime_type = "image/jpeg"

    orig_caption = message.caption or ""
    quality = extract_quality(f"{file_name} {orig_caption}")

    return {
        "file_name": file_name,
        "clean_name": clean_filename(file_name),
        "file_size": humanbytes(file_size),
        "duration": convert(duration),
        "quality": quality,
        "mime_type": mime_type,
        "original_caption": orig_caption,
        "channel_name": message.chat.title or "",
    }


def _render_caption(template: str, meta: dict) -> str:
    rendered = template
    replacements = {
        "{file_name}": meta["file_name"],
        "{filename}": meta["file_name"],
        "{clean_name}": meta["clean_name"],
        "{file_size}": meta["file_size"],
        "{filesize}": meta["file_size"],
        "{duration}": meta["duration"],
        "{quality}": meta["quality"],
        "{mime_type}": meta["mime_type"],
        "{caption}": meta["original_caption"],
        "{original_caption}": meta["original_caption"],
        "{channel_name}": meta["channel_name"],
    }
    for key, val in replacements.items():
        rendered = rendered.replace(key, val)
    return rendered[:1024]


@Client.on_message(
    filters.channel
    & (
        filters.document
        | filters.video
        | filters.audio
        | filters.photo
        | filters.animation
    )
)
async def auto_edit_channel_caption(client: Client, message: Message):
    channel_id = message.chat.id
    channel_cfg = await db.get_channel_config(channel_id)

    if channel_cfg and channel_cfg.get("enabled") is False:
        return

    template = None
    if channel_cfg and channel_cfg.get("caption"):
        template = channel_cfg["caption"]
    else:
        template = await db.get_global_caption() or Config.DEFAULT_CAPTION

    if not template:
        return

    meta = _extract_media_meta(message)
    new_caption = _render_caption(template, meta)

    try:
        await message.edit_caption(caption=new_caption, parse_mode=ParseMode.HTML)
    except FloodWait as e:
        await asyncio.sleep(e.value + 1)
        try:
            await message.edit_caption(caption=new_caption, parse_mode=ParseMode.HTML)
        except Exception as retry_err:
            logger.warning("Retry edit_caption failed in %s: %s", channel_id, retry_err)
    except (MessageNotModified, ChatAdminRequired, ChannelInvalid, MessageIdInvalid):
        pass
    except RPCError as err:
        # Fallback to plain text if template has invalid HTML tags
        logger.warning("HTML edit_caption failed (%s), retrying plain text", err)
        try:
            await message.edit_caption(caption=new_caption, parse_mode=None)
        except Exception as plain_err:
            logger.warning("Plain edit_caption failed in %s: %s", channel_id, plain_err)

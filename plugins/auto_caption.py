import asyncio
import logging
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.errors import (
    ChannelInvalid,
    ChatAdminRequired,
    FloodWait,
    MessageIdInvalid,
    MessageNotModified,
    RPCError,
)
from pyrogram.types import Message

from helper.database import db
from helper.utils import (
    build_url_markup,
    clean_filename,
    convert,
    extract_language,
    extract_quality,
    extract_year,
    humanbytes,
    render_channel_caption,
)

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
    combined = f"{file_name} {orig_caption}"

    return {
        "file_name": file_name,
        "clean_name": clean_filename(file_name),
        "file_size": humanbytes(file_size),
        "duration": convert(duration),
        "quality": extract_quality(combined),
        "language": extract_language(combined),
        "year": extract_year(combined),
        "mime_type": mime_type,
        "original_caption": orig_caption,
        "channel_name": message.chat.title or "",
    }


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
    channel_cfg = await db.get_channel(channel_id)

    if not channel_cfg:
        return
    if not channel_cfg.get("auto_caption", True):
        return

    meta = _extract_media_meta(message)
    new_caption = render_channel_caption(channel_cfg, meta)
    markup = build_url_markup(channel_cfg.get("buttons") or [])

    if not new_caption and not markup:
        return

    try:
        await message.edit_caption(
            caption=new_caption,
            parse_mode=ParseMode.HTML,
            reply_markup=markup,
        )
    except FloodWait as e:
        await asyncio.sleep(e.value + 1)
        try:
            await message.edit_caption(
                caption=new_caption,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )
        except Exception as retry_err:
            logger.warning("Retry edit_caption failed in %s: %s", channel_id, retry_err)
    except (MessageNotModified, ChatAdminRequired, ChannelInvalid, MessageIdInvalid):
        pass
    except RPCError as err:
        logger.warning("HTML edit_caption failed (%s), retrying plain text", err)
        try:
            await message.edit_caption(
                caption=new_caption,
                parse_mode=None,
                reply_markup=markup,
            )
        except Exception as plain_err:
            logger.warning("Plain edit_caption failed in %s: %s", channel_id, plain_err)

    sticker_id = channel_cfg.get("sticker_id")
    if sticker_id:
        try:
            await client.send_sticker(channel_id, sticker_id)
        except FloodWait as e:
            await asyncio.sleep(e.value + 1)
            try:
                await client.send_sticker(channel_id, sticker_id)
            except Exception:
                pass
        except Exception:
            pass

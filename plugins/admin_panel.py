import asyncio
import logging
import os
import sys
import time

from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.errors import FloodWait, InputUserDeactivated, PeerIdInvalid, UserIsBlocked
from pyrogram.types import Message

from config import Config
from helper.database import db
from helper.utils import convert

logger = logging.getLogger(__name__)


@Client.on_message(filters.private & filters.command(["ping", "p"]))
async def ping_cmd(client: Client, message: Message):
    start_t = time.time()
    msg = await message.reply_text("Pinging...")
    delta = (time.time() - start_t) * 1000
    await msg.edit_text(f"🏓 Pong! <code>{delta:.2f} ms</code>", parse_mode=ParseMode.HTML)


@Client.on_message(filters.private & filters.command(["stats", "status"]) & filters.user(Config.ADMIN))
async def stats_cmd(client: Client, message: Message):
    total_users = await db.total_users_count()
    total_channels = await db.total_channels_count()
    uptime = convert(int(time.time() - Config.BOT_UPTIME))
    await message.reply_text(
        f"<b>📊 Bot Status</b>\n\n"
        f"• <b>Uptime:</b> <code>{uptime}</code>\n"
        f"• <b>Total Users:</b> <code>{total_users}</code>\n"
        f"• <b>Connected Channels:</b> <code>{total_channels}</code>",
        parse_mode=ParseMode.HTML,
    )


@Client.on_message(filters.private & filters.command("restart") & filters.user(Config.ADMIN))
async def restart_cmd(client: Client, message: Message):
    await message.reply_text("🔄 Bot restart ho raha hai...")
    os.execl(sys.executable, sys.executable, "bot.py")


@Client.on_message(filters.private & filters.command("broadcast") & filters.user(Config.ADMIN) & filters.reply)
async def broadcast_cmd(client: Client, message: Message):
    all_users = await db.get_all_users()
    broadcast_msg = message.reply_to_message
    sts_msg = await message.reply_text("📢 Broadcast start ho raha hai...")

    done = 0
    success = 0
    failed = 0

    async for user in all_users:
        uid = user["_id"]
        try:
            await broadcast_msg.copy(chat_id=uid)
            success += 1
        except FloodWait as e:
            await asyncio.sleep(e.value + 1)
            try:
                await broadcast_msg.copy(chat_id=uid)
                success += 1
            except Exception:
                failed += 1
        except (InputUserDeactivated, UserIsBlocked, PeerIdInvalid):
            await db.delete_user(uid)
            failed += 1
        except Exception as e:
            logger.warning("Broadcast error for %s: %s", uid, e)
            failed += 1
        done += 1
        if done % 25 == 0:
            await sts_msg.edit_text(
                f"Broadcast chal raha hai...\nTotal: {done} | Success: {success} | Failed: {failed}"
            )

    await sts_msg.edit_text(
        f"✅ <b>Broadcast Complete</b>\nTotal: {done}\nSuccess: {success}\nFailed: {failed}",
        parse_mode=ParseMode.HTML,
    )

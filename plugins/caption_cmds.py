from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import Config, Txt
from helper.database import db
from helper.utils import send_log


def _is_admin(user_id: int) -> bool:
    if not Config.ADMIN:
        return True
    return user_id in Config.ADMIN


@Client.on_message(filters.private & filters.command("start"))
async def start_cmd(client: Client, message: Message):
    user = message.from_user
    if not await db.is_user_exist(user.id):
        await db.add_user(user.id)
        await send_log(client, user)

    buttons = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("📖 Guide & Placeholders", callback_data="help_menu"),
                InlineKeyboardButton("📝 Current Caption", callback_data="view_cap"),
            ]
        ]
    )
    text = Txt.START_TXT.format(mention=user.mention)

    if Config.START_PIC:
        await message.reply_photo(
            photo=Config.START_PIC,
            caption=text,
            parse_mode=ParseMode.HTML,
            reply_markup=buttons,
        )
    else:
        await message.reply_text(
            text=text,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=buttons,
        )


@Client.on_message(filters.private & filters.command("help"))
async def help_cmd(client: Client, message: Message):
    await message.reply_text(
        Txt.HELP_TXT,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


@Client.on_message(filters.private & filters.command("set_caption"))
async def set_caption_cmd(client: Client, message: Message):
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ Sirf Bot Admin hi caption change kar sakta hai.")

    caption_text = None
    if message.reply_to_message:
        replied = message.reply_to_message
        if replied.text:
            caption_text = replied.text.html
        elif replied.caption:
            caption_text = replied.caption.html
    elif len(message.command) > 1:
        # Preserve newlines/HTML after "/set_caption "
        raw_html = message.text.html
        parts = raw_html.split(None, 1)
        if len(parts) > 1:
            caption_text = parts[1].strip()

    if not caption_text:
        return await message.reply_text(
            "<b>Caption set karne ke liye:</b>\n"
            "<code>/set_caption &lt;b&gt;{file_name}&lt;/b&gt;\nSize: {file_size}</code>\n\n"
            "Ya kisi message par reply karke <code>/set_caption</code> bhejein.",
            parse_mode=ParseMode.HTML,
        )

    await db.set_global_caption(caption_text)
    await message.reply_text(
        f"✅ <b>Global Caption Save Ho Gaya!</b>\n\n"
        f"Ab jis bhi channel me bot Admin hoga, har nayi file par ye caption set ho jayega:\n\n"
        f"<code>{caption_text}</code>",
        parse_mode=ParseMode.HTML,
    )


@Client.on_message(filters.private & filters.command(["see_caption", "view_caption"]))
async def see_caption_cmd(client: Client, message: Message):
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ Sirf Bot Admin hi dekh sakta hai.")

    caption = await db.get_global_caption() or Config.DEFAULT_CAPTION
    if not caption:
        return await message.reply_text("ℹ️ Abhi koi global caption set nahi hai. <code>/set_caption</code> use karein.", parse_mode=ParseMode.HTML)

    await message.reply_text(
        f"<b>📝 Current Global Caption:</b>\n\n{caption}",
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


@Client.on_message(filters.private & filters.command("del_caption"))
async def del_caption_cmd(client: Client, message: Message):
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ Sirf Bot Admin hi delete kar sakta hai.")

    await db.delete_global_caption()
    await message.reply_text("🗑️ Global caption delete kar diya gaya hai.")


@Client.on_message(filters.private & filters.command("set_ch_caption"))
async def set_channel_caption_cmd(client: Client, message: Message):
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ Sirf Bot Admin hi set kar sakta hai.")

    args = message.text.html.split(None, 2)
    if len(args) < 2 or not args[1].lstrip("-").isdigit():
        return await message.reply_text(
            "<b>Usage:</b>\n<code>/set_ch_caption -1001234567890 Aapka Caption</code>\n"
            "Ya kisi message par reply karke: <code>/set_ch_caption -1001234567890</code>",
            parse_mode=ParseMode.HTML,
        )

    channel_id = int(args[1])
    caption_text = None
    if message.reply_to_message:
        replied = message.reply_to_message
        caption_text = replied.text.html if replied.text else (replied.caption.html if replied.caption else None)
    elif len(args) >= 3:
        caption_text = args[2].strip()

    if not caption_text:
        return await message.reply_text("❌ Caption text bhi likhein ya message par reply karein.")

    title = ""
    try:
        chat = await client.get_chat(channel_id)
        title = chat.title or ""
    except Exception:
        pass

    await db.set_channel_caption(channel_id, caption_text, title)
    await message.reply_text(
        f"✅ Channel <code>{channel_id}</code> ({title or Unknown}) ke liye custom caption save ho gaya!",
        parse_mode=ParseMode.HTML,
    )


@Client.on_message(filters.private & filters.command("del_ch_caption"))
async def del_channel_caption_cmd(client: Client, message: Message):
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ Sirf Bot Admin hi delete kar sakta hai.")

    if len(message.command) < 2 or not message.command[1].lstrip("-").isdigit():
        return await message.reply_text("Usage: <code>/del_ch_caption -1001234567890</code>", parse_mode=ParseMode.HTML)

    channel_id = int(message.command[1])
    await db.delete_channel_caption(channel_id)
    await message.reply_text(
        f"🗑️ Channel <code>{channel_id}</code> ka custom caption hata diya gaya (ab global caption use hoga).",
        parse_mode=ParseMode.HTML,
    )


@Client.on_message(filters.private & filters.command("channels"))
async def list_channels_cmd(client: Client, message: Message):
    if not _is_admin(message.from_user.id):
        return await message.reply_text("❌ Sirf Bot Admin hi dekh sakta hai.")

    items = await db.list_channels()
    if not items:
        return await message.reply_text("ℹ️ Koi channel-specific caption set nahi hai. Sab channels par Global Caption apply hoga.")

    lines = ["<b>📢 Channel-Specific Captions:</b>\n"]
    for item in items:
        cid = item["_id"]
        title = item.get("title") or "Channel"
        lines.append(f"• <b>{title}</b> (<code>{cid}</code>)")
    await message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)


@Client.on_callback_query()
async def cb_handler(client: Client, query: CallbackQuery):
    if query.data == "help_menu":
        await query.message.edit_text(
            Txt.HELP_TXT,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("⬅️ Back", callback_data="start_home")]]
            ),
        )
    elif query.data == "view_cap":
        if not _is_admin(query.from_user.id):
            return await query.answer("Sirf Admin dekh sakta hai.", show_alert=True)
        caption = await db.get_global_caption() or Config.DEFAULT_CAPTION or "Koi caption set nahi hai."
        await query.message.edit_text(
            f"<b>📝 Current Global Caption:</b>\n\n{caption}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("⬅️ Back", callback_data="start_home")]]
            ),
        )
    elif query.data == "start_home":
        await query.message.edit_text(
            Txt.START_TXT.format(mention=query.from_user.mention),
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton("📖 Guide & Placeholders", callback_data="help_menu"),
                        InlineKeyboardButton("📝 Current Caption", callback_data="view_cap"),
                    ]
                ]
            ),
        )

import html
from pyrogram import Client, filters
from pyrogram.enums import ChatMemberStatus, ChatType, ParseMode
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import Config, Txt
from helper.database import db
from helper.utils import parse_buttons, send_log

USER_STATES = {}


def _is_global_admin(user_id: int) -> bool:
    return bool(Config.ADMIN and user_id in Config.ADMIN)


def _start_markup() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("♻️ Connections ♻️", callback_data="panel_channels")],
        [InlineKeyboardButton("📖 Help & Placeholders", callback_data="panel_help")],
    ]
    extra = []
    if Config.UPDATE_CHANNEL:
        url = Config.UPDATE_CHANNEL if Config.UPDATE_CHANNEL.startswith("http") else f"https://t.me/{Config.UPDATE_CHANNEL.lstrip('@')}"
        extra.append(InlineKeyboardButton("Update Channel", url=url))
    if Config.SUPPORT_GROUP:
        url = Config.SUPPORT_GROUP if Config.SUPPORT_GROUP.startswith("http") else f"https://t.me/{Config.SUPPORT_GROUP.lstrip('@')}"
        extra.append(InlineKeyboardButton("Support Group", url=url))
    if extra:
        rows.append(extra)
    return InlineKeyboardMarkup(rows)


async def _edit_or_send(message: Message, text: str, markup: InlineKeyboardMarkup = None):
    try:
        if message.photo:
            await message.edit_caption(
                caption=text,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )
        else:
            await message.edit_text(
                text=text,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
                reply_markup=markup,
            )
    except Exception:
        await message.reply_text(
            text=text,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=markup,
        )


def _channels_panel_content(channels: list):
    text = (
        "<b>🔧 Channel Settings Panel</b>\n\n"
        f"• <b>Total Connected Channels:</b> <code>{len(channels)}</code>\n\n"
        "Use the buttons below to edit or add your connected channels."
    )
    rows = []
    for ch in channels:
        title = ch.get("title") or str(ch["_id"])
        rows.append([InlineKeyboardButton(title, callback_data=f"ch_open:{ch['_id']}")])
    rows.append([InlineKeyboardButton("➕ Add Channel ➕", callback_data="ch_add")])
    rows.append([InlineKeyboardButton("⬅️ BACK ⬅️", callback_data="panel_home")])
    return text, InlineKeyboardMarkup(rows)


def _channel_detail_content(ch: dict):
    cid = ch["_id"]
    title = html.escape(ch.get("title") or "Unknown")
    uname = ch.get("username") or "Private"
    if uname != "Private" and not uname.startswith("@"):
        uname = f"@{uname}"

    auto_on = ch.get("auto_caption", True)
    rev_on = ch.get("caption_reversal", False)
    details_on = ch.get("media_details", True)

    text = (
        "<b>🔍 YOUR CHANNEL DETAILS</b>\n\n"
        f"➣ <b>TITLE :</b> {title}\n"
        f"➣ <b>CHANNEL ID :</b> <code>{cid}</code>\n"
        f"➣ <b>USERNAME :</b> {html.escape(uname)}"
    )

    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Auto Caption", callback_data=f"ch_info:{cid}"),
                InlineKeyboardButton("ON ✅" if auto_on else "OFF ❌", callback_data=f"ch_toggle_auto:{cid}"),
            ],
            [
                InlineKeyboardButton("Caption Reversal", callback_data=f"ch_info:{cid}"),
                InlineKeyboardButton("Enabled ✅" if rev_on else "Disabled ❌", callback_data=f"ch_toggle_rev:{cid}"),
            ],
            [
                InlineKeyboardButton("Media Details", callback_data=f"ch_info:{cid}"),
                InlineKeyboardButton("Enabled ✅" if details_on else "Disabled ❌", callback_data=f"ch_toggle_meta:{cid}"),
            ],
            [
                InlineKeyboardButton("✏️ Caption", callback_data=f"ch_set_cap:{cid}"),
                InlineKeyboardButton("🏮 Button", callback_data=f"ch_set_btn:{cid}"),
            ],
            [
                InlineKeyboardButton("📝 Words", callback_data=f"ch_words:{cid}"),
                InlineKeyboardButton("🎉 Stickers", callback_data=f"ch_set_stk:{cid}"),
            ],
            [
                InlineKeyboardButton("✨ Prefix", callback_data=f"ch_set_pre:{cid}"),
                InlineKeyboardButton("✨ Suffix", callback_data=f"ch_set_suf:{cid}"),
            ],
            [
                InlineKeyboardButton("❌ Remove ❌", callback_data=f"ch_remove:{cid}"),
                InlineKeyboardButton("⬅️ Back", callback_data="panel_channels"),
            ],
        ]
    )
    return text, markup


@Client.on_message(filters.private & filters.command("start"))
async def start_cmd(client: Client, message: Message):
    user = message.from_user
    USER_STATES.pop(user.id, None)

    if not await db.is_user_exist(user.id):
        await db.add_user(user.id)
        await send_log(client, user)

    text = Txt.START_TXT.format(mention=user.mention)
    markup = _start_markup()

    if Config.START_PIC:
        try:
            await message.reply_photo(
                photo=Config.START_PIC,
                caption=text,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )
            return
        except Exception:
            pass

    await message.reply_text(
        text=text,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
        reply_markup=markup,
    )


@Client.on_message(filters.private & filters.command("help"))
async def help_cmd(client: Client, message: Message):
    USER_STATES.pop(message.from_user.id, None)
    await message.reply_text(
        Txt.HELP_TXT,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("♻️ Connections ♻️", callback_data="panel_channels")]]
        ),
    )


@Client.on_message(filters.private & filters.command("channels"))
async def channels_cmd(client: Client, message: Message):
    uid = message.from_user.id
    USER_STATES.pop(uid, None)
    channels = await db.get_user_channels(uid, _is_global_admin(uid))
    text, markup = _channels_panel_content(channels)

    if Config.START_PIC:
        try:
            await message.reply_photo(
                photo=Config.START_PIC,
                caption=text,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )
            return
        except Exception:
            pass

    await message.reply_text(
        text=text,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
        reply_markup=markup,
    )


@Client.on_callback_query()
async def panel_callbacks(client: Client, query: CallbackQuery):
    uid = query.from_user.id
    data = query.data or ""

    if data == "panel_home":
        USER_STATES.pop(uid, None)
        await _edit_or_send(
            query.message,
            Txt.START_TXT.format(mention=query.from_user.mention),
            _start_markup(),
        )
        return

    if data == "panel_help":
        USER_STATES.pop(uid, None)
        await _edit_or_send(
            query.message,
            Txt.HELP_TXT,
            InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data="panel_home")]]),
        )
        return

    if data == "panel_channels":
        USER_STATES.pop(uid, None)
        channels = await db.get_user_channels(uid, _is_global_admin(uid))
        text, markup = _channels_panel_content(channels)
        await _edit_or_send(query.message, text, markup)
        return

    if data == "ch_add":
        USER_STATES[uid] = {"action": "add_channel", "channel_id": 0}
        await _edit_or_send(
            query.message,
            "<b>➕ Connect New Channel</b>\n\n"
            "1. Pehle mujhe apne channel me <b>Admin</b> banayein (<i>Edit Messages</i> permission ke saath).\n"
            "2. Ab us channel se koi bhi ek post yahan <b>Forward</b> karein (ya Channel ID <code>-100...</code> bhejein).",
            InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="panel_channels")]]),
        )
        return

    if ":" not in data:
        await query.answer()
        return

    action, cid_str = data.split(":", 1)
    if not cid_str.lstrip("-").isdigit():
        await query.answer()
        return
    cid = int(cid_str)

    ch = await db.get_channel(cid)
    if not ch:
        await query.answer("Channel not found!", show_alert=True)
        channels = await db.get_user_channels(uid, _is_global_admin(uid))
        text, markup = _channels_panel_content(channels)
        await _edit_or_send(query.message, text, markup)
        return

    if ch.get("owner_id") != uid and not _is_global_admin(uid):
        await query.answer("Aap is channel ke owner nahi hain.", show_alert=True)
        return

    if action == "ch_info":
        await query.answer("Right side ke button se On/Off toggle karein.", show_alert=False)
        return

    if action == "ch_open":
        USER_STATES.pop(uid, None)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_toggle_auto":
        await db.update_channel(cid, {"auto_caption": not ch.get("auto_caption", True)})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_toggle_rev":
        await db.update_channel(cid, {"caption_reversal": not ch.get("caption_reversal", False)})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_toggle_meta":
        await db.update_channel(cid, {"media_details": not ch.get("media_details", True)})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_set_cap":
        USER_STATES[uid] = {"action": "set_caption", "channel_id": cid}
        cap_val = ch.get("caption")
        curr_cap = html.escape(cap_val) if cap_val else "None"
        await _edit_or_send(
            query.message,
            "<b>✏️ Set Custom Caption</b>\n\n"
            f"<b>Current Caption:</b>\n<code>{curr_cap}</code>\n\n"
            "Naya caption message bhejein (HTML formatting & placeholders jaise <code>{file_name}</code>, <code>{clean_name}</code>, <code>{file_size}</code>, <code>{duration}</code>, <code>{quality}</code>, <code>{language}</code>, <code>{caption}</code> use kar sakte hain).",
            InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("🗑️ Reset Caption", callback_data=f"ch_clr_cap:{cid}")],
                    [InlineKeyboardButton("⬅️ Back", callback_data=f"ch_open:{cid}")],
                ]
            ),
        )
        return

    if action == "ch_clr_cap":
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"caption": None})
        await query.answer("Caption reset ho gaya!", show_alert=True)
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_set_btn":
        USER_STATES[uid] = {"action": "set_buttons", "channel_id": cid}
        existing_rows = ch.get("buttons") or []
        btn_preview = "None"
        if existing_rows:
            btn_preview = "\n".join(
                " | ".join(f"{b['text']} - {b['url']}" for b in row) for row in existing_rows
            )
        await _edit_or_send(
            query.message,
            "<b>🏮 Set Inline URL Buttons</b>\n\n"
            f"<b>Current Buttons:</b>\n<code>{html.escape(btn_preview)}</code>\n\n"
            "<b>Format:</b>\n"
            "<code>Join Channel - https://t.me/yourchannel</code>\n\n"
            "Same line me 2 buttons ke liye <code>|</code> lagayein:\n"
            "<code>Channel - https://t.me/ch1 | Backup - https://t.me/ch2</code>\n"
            "New row ke liye next line me likhein.",
            InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("🗑️ Clear Buttons", callback_data=f"ch_clr_btn:{cid}")],
                    [InlineKeyboardButton("⬅️ Back", callback_data=f"ch_open:{cid}")],
                ]
            ),
        )
        return

    if action == "ch_clr_btn":
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"buttons": []})
        await query.answer("Buttons clear ho gaye!", show_alert=True)
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_words":
        USER_STATES.pop(uid, None)
        rem = ch.get("remove_words") or []
        rep = ch.get("replace_words") or {}
        summary = f"\n\n<b>Active Filters:</b> Remove ({len(rem)}) | Replace ({len(rep)})"
        await _edit_or_send(
            query.message,
            Txt.WORDS_TXT + summary,
            InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton("🧹 Remove Text", callback_data=f"ch_rem_word:{cid}"),
                        InlineKeyboardButton("🔁 Replace Text", callback_data=f"ch_rep_word:{cid}"),
                    ],
                    [InlineKeyboardButton("🗑️ Clear All Word Filters", callback_data=f"ch_clr_words:{cid}")],
                    [InlineKeyboardButton("⬅️ BACK ⬅️", callback_data=f"ch_open:{cid}")],
                ]
            ),
        )
        return

    if action == "ch_rem_word":
        USER_STATES[uid] = {"action": "add_remove_words", "channel_id": cid}
        rem = ch.get("remove_words") or []
        rem_str = ", ".join(rem) if rem else "None"
        await _edit_or_send(
            query.message,
            "<b>🧹 Remove Text</b>\n\n"
            f"<b>Current Removed Words:</b> <code>{html.escape(rem_str)}</code>\n\n"
            "Wo words, @usernames, ya links bhejein jinhe file name / caption se hatana hai (ek se zyada ke liye new line ya comma use karein):",
            InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data=f"ch_words:{cid}")]]),
        )
        return

    if action == "ch_rep_word":
        USER_STATES[uid] = {"action": "add_replace_words", "channel_id": cid}
        rep = ch.get("replace_words") or {}
        rep_str = "\n".join(f"{k} | {v}" for k, v in rep.items()) if rep else "None"
        await _edit_or_send(
            query.message,
            "<b>🔁 Replace Text</b>\n\n"
            f"<b>Current Replacements:</b>\n<code>{html.escape(rep_str)}</code>\n\n"
            "Replace karne ke liye format bhejein (har line me ek):\n"
            "<code>purana_word | naya_word</code>",
            InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back", callback_data=f"ch_words:{cid}")]]),
        )
        return

    if action == "ch_clr_words":
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"remove_words": [], "replace_words": {}})
        await query.answer("Word filters clear ho gaye!", show_alert=True)
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_set_pre":
        USER_STATES[uid] = {"action": "set_prefix", "channel_id": cid}
        curr = ch.get("prefix") or "None"
        await _edit_or_send(
            query.message,
            f"<b>✨ Set Caption Prefix</b>\n\n<b>Current:</b> <code>{html.escape(curr)}</code>\n\nPrefix text bhejein (ye har caption ke upar add hoga):",
            InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("🗑️ Clear Prefix", callback_data=f"ch_clr_pre:{cid}")],
                    [InlineKeyboardButton("⬅️ Back", callback_data=f"ch_open:{cid}")],
                ]
            ),
        )
        return

    if action == "ch_clr_pre":
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"prefix": ""})
        await query.answer("Prefix removed!", show_alert=True)
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_set_suf":
        USER_STATES[uid] = {"action": "set_suffix", "channel_id": cid}
        curr = ch.get("suffix") or "None"
        await _edit_or_send(
            query.message,
            f"<b>✨ Set Caption Suffix</b>\n\n<b>Current:</b> <code>{html.escape(curr)}</code>\n\nSuffix text bhejein (ye har caption ke niche add hoga):",
            InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("🗑️ Clear Suffix", callback_data=f"ch_clr_suf:{cid}")],
                    [InlineKeyboardButton("⬅️ Back", callback_data=f"ch_open:{cid}")],
                ]
            ),
        )
        return

    if action == "ch_clr_suf":
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"suffix": ""})
        await query.answer("Suffix removed!", show_alert=True)
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_set_stk":
        USER_STATES[uid] = {"action": "set_sticker", "channel_id": cid}
        curr = "Enabled ✅" if ch.get("sticker_id") else "Disabled ❌"
        await _edit_or_send(
            query.message,
            f"<b>🎉 Auto Sticker</b>\n\n<b>Status:</b> {curr}\n\n"
            "Koi bhi sticker bhejein—jab bhi channel me nayi file aayegi, caption edit karne ke baad bot ye sticker send karega.",
            InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("🗑️ Remove Sticker", callback_data=f"ch_clr_stk:{cid}")],
                    [InlineKeyboardButton("⬅️ Back", callback_data=f"ch_open:{cid}")],
                ]
            ),
        )
        return

    if action == "ch_clr_stk":
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"sticker_id": None})
        await query.answer("Sticker removed!", show_alert=True)
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await _edit_or_send(query.message, text, markup)
        return

    if action == "ch_remove":
        title = html.escape(ch.get("title") or str(cid))
        await _edit_or_send(
            query.message,
            f"<b>⚠️ Remove Channel?</b>\n\nKya aap <b>{title}</b> ko disconnect karna chahte hain?",
            InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton("✅ Yes, Remove", callback_data=f"ch_remove_yes:{cid}"),
                        InlineKeyboardButton("❌ Cancel", callback_data=f"ch_open:{cid}"),
                    ]
                ]
            ),
        )
        return

    if action == "ch_remove_yes":
        USER_STATES.pop(uid, None)
        await db.remove_channel(cid)
        await query.answer("Channel removed!", show_alert=True)
        channels = await db.get_user_channels(uid, _is_global_admin(uid))
        text, markup = _channels_panel_content(channels)
        await _edit_or_send(query.message, text, markup)
        return


@Client.on_message(filters.private & ~filters.command(["start", "help", "channels", "ping", "p", "stats", "status", "restart", "broadcast"]))
async def state_input_handler(client: Client, message: Message):
    uid = message.from_user.id
    state = USER_STATES.get(uid)
    if not state:
        return

    action = state["action"]
    cid = state["channel_id"]

    if action == "add_channel":
        target_chat = None
        if message.forward_from_chat and message.forward_from_chat.type == ChatType.CHANNEL:
            target_chat = message.forward_from_chat
        elif message.text and message.text.strip().lstrip("-").isdigit():
            try:
                target_chat = await client.get_chat(int(message.text.strip()))
            except Exception as err:
                return await message.reply_text(
                    f"❌ Channel nahi mila: <code>{html.escape(str(err))}</code>\nMake sure bot channel me Admin ho.",
                    parse_mode=ParseMode.HTML,
                )
        else:
            return await message.reply_text(
                "❌ Kripya apne channel ki koi post yahan <b>Forward</b> karein ya valid Channel ID (<code>-100...</code>) bhejein.",
                parse_mode=ParseMode.HTML,
            )

        if target_chat.type != ChatType.CHANNEL:
            return await message.reply_text("❌ Ye ek Channel nahi hai. Sirf Channel se post forward karein.")

        try:
            bot_member = await client.get_chat_member(target_chat.id, "me")
            if bot_member.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
                return await message.reply_text("❌ Main is channel me Admin nahi hoon! Pehle mujhe Admin banayein.")
            if bot_member.privileges and not bot_member.privileges.can_edit_messages:
                return await message.reply_text("⚠️ Mujhe is channel me <b>Edit Messages</b> permission dein, phir try karein.", parse_mode=ParseMode.HTML)
        except Exception as err:
            return await message.reply_text(f"❌ Admin check fail: <code>{html.escape(str(err))}</code>", parse_mode=ParseMode.HTML)

        if not _is_global_admin(uid):
            try:
                user_member = await client.get_chat_member(target_chat.id, uid)
                if user_member.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
                    return await message.reply_text("❌ Aap is channel ke Admin/Owner nahi hain.")
            except Exception:
                return await message.reply_text("❌ Verify nahi ho paya ki aap is channel ke Admin hain.")

        USER_STATES.pop(uid, None)
        ch = await db.connect_channel(
            target_chat.id,
            uid,
            target_chat.title or "Channel",
            target_chat.username or "Private",
        )
        text, markup = _channel_detail_content(ch)
        await message.reply_text(
            f"✅ <b>Channel Connected Successfully!</b>\n\n{text}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=markup,
        )
        return

    ch = await db.get_channel(cid)
    if not ch:
        USER_STATES.pop(uid, None)
        return await message.reply_text("❌ Channel ab connected nahi hai. /channels use karein.")

    if action == "set_caption":
        if not message.text:
            return await message.reply_text("❌ Kripya text caption bhejein.")
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"caption": message.text.html})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await message.reply_text(
            f"✅ <b>Caption Saved!</b>\n\n{text}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=markup,
        )
        return

    if action == "set_buttons":
        if not message.text:
            return await message.reply_text("❌ Button text aur URL bhejein.")
        parsed = parse_buttons(message.text)
        if not parsed:
            return await message.reply_text(
                "❌ Format galat hai!\nExample:\n<code>Join Channel - https://t.me/yourchannel</code>",
                parse_mode=ParseMode.HTML,
            )
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"buttons": parsed})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await message.reply_text(
            f"✅ <b>Buttons Saved!</b>\n\n{text}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=markup,
        )
        return

    if action == "add_remove_words":
        if not message.text:
            return await message.reply_text("❌ Hatane wale words bhejein.")
        new_words = [
            w.strip()
            for part in message.text.splitlines()
            for w in part.split(",")
            if w.strip()
        ]
        existing = ch.get("remove_words") or []
        merged = list(dict.fromkeys(existing + new_words))
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"remove_words": merged})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await message.reply_text(
            f"✅ <b>Remove Words Updated ({len(merged)} active)!</b>\n\n{text}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=markup,
        )
        return

    if action == "add_replace_words":
        if not message.text:
            return await message.reply_text("❌ Replace pairs bhejein (e.g. <code>old | new</code>).", parse_mode=ParseMode.HTML)
        rep = dict(ch.get("replace_words") or {})
        added = 0
        for line in message.text.splitlines():
            if "|" in line:
                old_w, new_w = line.split("|", 1)
                if old_w.strip():
                    rep[old_w.strip()] = new_w.strip()
                    added += 1
        if not added:
            return await message.reply_text("❌ Format: <code>purana_word | naya_word</code>", parse_mode=ParseMode.HTML)
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"replace_words": rep})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await message.reply_text(
            f"✅ <b>Replace Words Updated!</b>\n\n{text}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=markup,
        )
        return

    if action == "set_prefix":
        if not message.text:
            return await message.reply_text("❌ Prefix text bhejein.")
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"prefix": message.text.html})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await message.reply_text(
            f"✅ <b>Prefix Saved!</b>\n\n{text}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=markup,
        )
        return

    if action == "set_suffix":
        if not message.text:
            return await message.reply_text("❌ Suffix text bhejein.")
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"suffix": message.text.html})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await message.reply_text(
            f"✅ <b>Suffix Saved!</b>\n\n{text}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=markup,
        )
        return

    if action == "set_sticker":
        if not message.sticker:
            return await message.reply_text("❌ Kripya ek valid Telegram Sticker bhejein.")
        USER_STATES.pop(uid, None)
        await db.update_channel(cid, {"sticker_id": message.sticker.file_id})
        ch = await db.get_channel(cid)
        text, markup = _channel_detail_content(ch)
        await message.reply_text(
            f"✅ <b>Auto Sticker Saved!</b>\n\n{text}",
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
            reply_markup=markup,
        )
        return

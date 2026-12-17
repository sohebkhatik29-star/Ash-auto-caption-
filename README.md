# Ash Auto Caption Bot

Advanced Telegram **Channel Auto-Caption Bot** with full interactive `/channels` inline control panel, built with Pyrogram 2.0 & MongoDB.

## Features
- **Channel Settings Panel (`/channels` & `Connections`):** Connect multiple channels by forwarding any message or entering channel ID
- **Per-Channel Controls:**
  - `Auto Caption` ON / OFF toggle
  - `Caption Reversal` Enabled / Disabled toggle
  - `Media Details` Enabled / Disabled toggle
  - `✏️ Caption` — HTML formatted caption with placeholders: `{file_name}`, `{clean_name}`, `{file_size}`, `{duration}`, `{quality}`, `{language}`, `{year}`, `{caption}`, `{channel_name}`
  - `🏮 Button` — Inline URL buttons (`Button - https://...` with `|` for same row)
  - `📝 Words` — `Remove Text` & `Replace Text` filters
  - `✨ Prefix` & `✨ Suffix`
  - `🎉 Stickers` — Optional auto sticker after media posts

## Environment Variables
- **Required:** `API_ID`, `API_HASH`, `BOT_TOKEN`, `DB_URL`, `ADMIN`
- **Optional:** `DB_NAME`, `LOG_CHANNEL`, `START_PIC`, `UPDATE_CHANNEL`, `SUPPORT_GROUP`, `PORT`, `WEBHOOK`

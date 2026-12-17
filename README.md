# Ash Auto Caption Bot

Lightweight Telegram **Channel Auto-Caption Bot** built with Pyrogram 2.0 & MongoDB.
Add the bot as an **Admin** (with *Edit Messages* permission) in any Telegram channel, set your caption once via `/set_caption`, and every media/file posted in that channel will automatically have its caption edited in-place.

## Features
- Instant in-place caption editing for Documents, Videos, Audio, Photos, and Animations in channels
- Global caption (`/set_caption`) + optional per-channel override (`/set_ch_caption`)
- Supports HTML formatting & replying to any formatted message
- Dynamic placeholders: `{file_name}`, `{clean_name}`, `{file_size}`, `{duration}`, `{quality}`, `{caption}`, `{channel_name}`
- FloodWait & Telegram 1024-char limit safe

## Required Environment Variables
- `API_ID` — From [my.telegram.org](https://my.telegram.org)
- `API_HASH` — From [my.telegram.org](https://my.telegram.org)
- `BOT_TOKEN` — From [@BotFather](https://t.me/BotFather)
- `DB_URL` — MongoDB Atlas URI
- `ADMIN` — Your Telegram User ID (space-separated if multiple)

## Optional Environment Variables
- `DB_NAME` — MongoDB database name (default: `AshAutoCaption`)
- `LOG_CHANNEL` — Log channel ID (`-100...`)
- `DEFAULT_CAPTION` — Fallback caption if none set via `/set_caption`
- `START_PIC` — Photo URL for `/start`
- `PORT` — Web server port (default: `8080`)
- `WEBHOOK` — `True` or `False` (default: `True`)

import logging
from datetime import datetime
from aiohttp import web
from pyrogram import Client, __version__, idle
from pyrogram.raw.all import layer
from pytz import timezone

from config import Config
from route import web_server

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logging.getLogger("pyrogram").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


class Bot(Client):
    def __init__(self):
        super().__init__(
            name="AshAutoCaptionBot",
            api_id=Config.API_ID,
            api_hash=Config.API_HASH,
            bot_token=Config.BOT_TOKEN,
            workers=100,
            plugins={"root": "plugins"},
            sleep_threshold=15,
        )

    async def start(self):
        await super().start()
        me = await self.get_me()
        self.mention = me.mention
        self.username = me.username

        if Config.WEBHOOK:
            app = web.AppRunner(await web_server())
            await app.setup()
            await web.TCPSite(app, "0.0.0.0", Config.PORT).start()
            logger.info("Web server started on port %s", Config.PORT)

        logger.info("%s (@%s) started successfully!", me.first_name, me.username)

        for admin_id in Config.ADMIN:
            try:
                await self.send_message(admin_id, f"<b>{me.first_name} Started! ✅</b>")
            except Exception:
                pass

        if Config.LOG_CHANNEL:
            try:
                curr = datetime.now(timezone("Asia/Kolkata"))
                date = curr.strftime("%d %B, %Y")
                time_str = curr.strftime("%I:%M:%S %p")
                await self.send_message(
                    Config.LOG_CHANNEL,
                    f"<b>{me.mention} Restarted!</b>\n\n"
                    f"📅 Date: <code>{date}</code>\n"
                    f"⏰ Time: <code>{time_str}</code>\n"
                    f"🤖 Pyrogram: <code>v{__version__} (Layer {layer})</code>",
                )
            except Exception as err:
                logger.warning("Could not send startup log to LOG_CHANNEL: %s", err)

    async def stop(self, *args):
        await super().stop()
        logger.info("Bot stopped.")


async def main():
    bot = Bot()
    await bot.start()
    await idle()
    await bot.stop()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

import motor.motor_asyncio
from config import Config


class Database:
    def __init__(self, uri: str, database_name: str):
        self._client = motor.motor_asyncio.AsyncIOMotorClient(uri)
        self.db = self._client[database_name]
        self.users = self.db.users
        self.settings = self.db.settings
        self.channels = self.db.channels

    async def add_user(self, user_id: int):
        if not await self.users.find_one({"_id": user_id}):
            await self.users.insert_one({"_id": user_id})

    async def is_user_exist(self, user_id: int) -> bool:
        return bool(await self.users.find_one({"_id": user_id}))

    async def total_users_count(self) -> int:
        return await self.users.count_documents({})

    async def get_all_users(self):
        return self.users.find({})

    async def delete_user(self, user_id: int):
        await self.users.delete_many({"_id": user_id})

    # Global caption (applies to all channels without custom override)
    async def set_global_caption(self, caption: str):
        await self.settings.update_one(
            {"_id": "global"},
            {"$set": {"caption": caption}},
            upsert=True,
        )

    async def get_global_caption(self):
        doc = await self.settings.find_one({"_id": "global"})
        return doc.get("caption") if doc else None

    async def delete_global_caption(self):
        await self.settings.update_one(
            {"_id": "global"},
            {"$set": {"caption": None}},
            upsert=True,
        )

    # Per-channel caption override
    async def set_channel_caption(self, channel_id: int, caption: str, title: str = ""):
        await self.channels.update_one(
            {"_id": channel_id},
            {"$set": {"caption": caption, "title": title, "enabled": True}},
            upsert=True,
        )

    async def get_channel_config(self, channel_id: int):
        return await self.channels.find_one({"_id": channel_id})

    async def delete_channel_caption(self, channel_id: int):
        await self.channels.delete_one({"_id": channel_id})

    async def list_channels(self):
        return await self.channels.find({}).to_list(length=100)


db = Database(Config.DB_URL, Config.DB_NAME)

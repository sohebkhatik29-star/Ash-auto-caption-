import motor.motor_asyncio
from config import Config


class Database:
    def __init__(self, uri: str, database_name: str):
        self._client = motor.motor_asyncio.AsyncIOMotorClient(uri)
        self.db = self._client[database_name]
        self.users = self.db.users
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

    async def connect_channel(self, channel_id: int, owner_id: int, title: str, username: str):
        existing = await self.channels.find_one({"_id": channel_id})
        if existing:
            await self.channels.update_one(
                {"_id": channel_id},
                {"$set": {"owner_id": owner_id, "title": title, "username": username}},
            )
            return await self.channels.find_one({"_id": channel_id})

        doc = {
            "_id": channel_id,
            "owner_id": owner_id,
            "title": title,
            "username": username,
            "auto_caption": True,
            "caption_reversal": False,
            "media_details": True,
            "caption": None,
            "buttons": [],
            "remove_words": [],
            "replace_words": {},
            "prefix": "",
            "suffix": "",
            "sticker_id": None,
        }
        await self.channels.insert_one(doc)
        return doc

    async def get_channel(self, channel_id: int):
        return await self.channels.find_one({"_id": channel_id})

    async def get_user_channels(self, owner_id: int, is_global_admin: bool = False):
        if is_global_admin:
            return await self.channels.find({}).to_list(length=100)
        return await self.channels.find({"owner_id": owner_id}).to_list(length=100)

    async def total_channels_count(self) -> int:
        return await self.channels.count_documents({})

    async def update_channel(self, channel_id: int, fields: dict):
        await self.channels.update_one({"_id": channel_id}, {"$set": fields})

    async def remove_channel(self, channel_id: int):
        await self.channels.delete_one({"_id": channel_id})


db = Database(Config.DB_URL, Config.DB_NAME)

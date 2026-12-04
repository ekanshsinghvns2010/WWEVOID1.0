import os
import traceback

import discord
from discord.ext import commands
from dotenv import load_dotenv

from database.database import Database

load_dotenv()  # only matters locally; harmless on the host
TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is not set in the environment.")


class WWEVoid(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True  # needed for the Users count in /ping
        super().__init__(command_prefix=commands.when_mentioned, intents=intents)
        self.db = Database()

    async def setup_hook(self):
        await self.db.connect()
        print(f"📦 Database ready, {len(self.db.dex)} dex entries loaded")

        for file in sorted(os.listdir("cogs")):
            if not file.endswith(".py") or file.startswith("_"):
                continue
            name = f"cogs.{file[:-3]}"
            try:
                await self.load_extension(name)
                print(f"✅ Loaded {name}")
            except commands.NoEntryPointError:
                print(f"⏭️  Skipped {name} (empty, no setup function yet)")
            except Exception:
                print(f"❌ Failed to load {name}")
                traceback.print_exc()

        await self.tree.sync()

    async def close(self):
        await self.db.close()
        await super().close()

    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")


bot = WWEVoid()
bot.run(TOKEN)
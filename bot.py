import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()  # only matters locally; harmless on the host
TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is not set in the environment.")


class WWEVoid(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True  # needed for the Users count in /ping
        super().__init__(command_prefix=commands.when_mentioned, intents=intents)

    async def setup_hook(self):
        # Auto-load every cog in the cogs/ folder
        for file in sorted(os.listdir("cogs")):
            if file.endswith(".py") and not file.startswith("_"):
                await self.load_extension(f"cogs.{file[:-3]}")
                print(f"Loaded cogs.{file[:-3]}")

        await self.tree.sync()  # registers slash commands

    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")


bot = WWEVoid()
bot.run(TOKEN)
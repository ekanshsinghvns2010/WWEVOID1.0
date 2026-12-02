
import os
import discord

from discord.ext import commands
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

# Bot intents
intents = discord.Intents.default()
intents.message_content = True

# Create bot
bot = commands.Bot(
    command_prefix="!",
    intents=intents,
    help_command=None
)


@bot.event
async def on_ready():
    print("================================")
    print("          WWE VOID")
    print("================================")
    print(f"Bot Name: {bot.user}")
    print(f"Bot ID: {bot.user.id}")
    print("Status: ONLINE")
    print("================================")


@bot.command(name="ping")
async def ping(ctx):
    latency = round(bot.latency * 1000)
    await ctx.reply(f"🟣 WWE VOID | Pong! {latency}ms")


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return

    print(f"Command Error: {error}")
    await ctx.reply("An error occurred while executing this command.")


if not TOKEN:
    raise ValueError("DISCORD_TOKEN is missing from .env!")


bot.run(TOKEN)


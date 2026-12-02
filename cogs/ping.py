import asyncio
import time

import discord
import psutil
from discord import app_commands
from discord.ext import commands

BOT_NAME = "WWE VOID"

EMOJIS = {
    "ping": "🏓",
    "api": "📡",
    "uptime": "⏱️",
    "cpu": "🖥️",
    "memory": "💾",
    "commands": "📊",
    "servers": "🏠",
    "users": "👥",
    "lib": "🐍",
}


def format_uptime(seconds: int) -> str:
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)

    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    return " ".join(parts)


def status_colour(ms: int) -> discord.Colour:
    if ms < 150:
        return discord.Colour.green()
    if ms < 300:
        return discord.Colour.gold()
    return discord.Colour.red()


class Ping(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.process = psutil.Process()
        self.process.cpu_percent(None)  # prime the counter
        self.commands_used = 0

    @commands.Cog.listener()
    async def on_app_command_completion(
        self, interaction: discord.Interaction, command
    ):
        self.commands_used += 1

    @app_commands.command(name="ping", description="Show WWE VOID's live system status")
    async def ping(self, interaction: discord.Interaction):
        # API round-trip
        t0 = time.perf_counter()
        await interaction.response.defer()
        api_ms = round((time.perf_counter() - t0) * 1000)

        ws_ms = round(self.bot.latency * 1000)

        # Bot's own CPU, measured over a short window
        await asyncio.sleep(0.5)
        cpu = min(self.process.cpu_percent(None), 100)

        memory_mb = self.process.memory_info().rss / (1024 * 1024)
        uptime = int(time.time() - self.process.create_time())

        servers = len(self.bot.guilds)
        users = len({m.id for g in self.bot.guilds for m in g.members if not m.bot})

        embed = discord.Embed(
            title=f"{EMOJIS['ping']} {BOT_NAME} • System Status",
            description=f"Live statistics for {BOT_NAME}.",
            colour=status_colour(max(ws_ms, api_ms)),
            timestamp=discord.utils.utcnow(),
        )

        embed.add_field(name=f"{EMOJIS['ping']} Gateway Latency", value=f"`{ws_ms} ms`", inline=True)
        embed.add_field(name=f"{EMOJIS['api']} API Latency", value=f"`{api_ms} ms`", inline=True)
        embed.add_field(name=f"{EMOJIS['uptime']} Uptime", value=f"`{format_uptime(uptime)}`", inline=True)

        embed.add_field(name=f"{EMOJIS['cpu']} CPU Usage", value=f"`{cpu:.1f}%`", inline=True)
        embed.add_field(name=f"{EMOJIS['memory']} Memory Usage", value=f"`{memory_mb:.1f} MB`", inline=True)
        embed.add_field(name=f"{EMOJIS['commands']} Commands Used", value=f"`{self.commands_used}` since restart", inline=True)

        embed.add_field(name=f"{EMOJIS['servers']} Servers", value=f"`{servers:,}`", inline=True)
        embed.add_field(name=f"{EMOJIS['users']} Users", value=f"`{users:,}`", inline=True)
        embed.add_field(name=f"{EMOJIS['lib']} discord.py", value=f"`{discord.__version__}`", inline=True)

        embed.set_footer(text=BOT_NAME)

        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Ping(bot))
import asyncio
import platform
import time

import discord
import psutil
from discord import app_commands
from discord.ext import commands


def bar(percent: float, length: int = 10) -> str:
    filled = round(percent / 100 * length)
    return "▰" * filled + "▱" * (length - filled)


def fmt_uptime(seconds: int) -> str:
    d, rem = divmod(seconds, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    parts = []
    if d:
        parts.append(f"{d}d")
    if h:
        parts.append(f"{h}h")
    if m:
        parts.append(f"{m}m")
    parts.append(f"{s}s")
    return " ".join(parts)


def latency_status(ms: int) -> tuple[str, discord.Colour]:
    if ms < 100:
        return "🟢 Excellent", discord.Colour.green()
    if ms < 250:
        return "🟡 Good", discord.Colour.gold()
    return "🔴 Slow", discord.Colour.red()


class Ping(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.start_time = time.time()
        self.process = psutil.Process()

    @app_commands.command(name="ping", description="Check bot latency and system stats")
    async def ping(self, interaction: discord.Interaction):
        # Measure API round-trip
        t0 = time.perf_counter()
        await interaction.response.defer()
        api_ms = round((time.perf_counter() - t0) * 1000)

        ws_ms = round(self.bot.latency * 1000)
        status, colour = latency_status(max(ws_ms, api_ms))

        # CPU (sampled off the event loop so the bot doesn't freeze)
        cpu = await asyncio.to_thread(psutil.cpu_percent, 0.5)
        ram = psutil.virtual_memory()
        bot_mem = self.process.memory_info().rss / 1024 / 1024

        uptime = fmt_uptime(int(time.time() - self.start_time))
        guilds = len(self.bot.guilds)
        humans = {m.id for g in self.bot.guilds for m in g.members if not m.bot}
        users = len(humans)

        embed = discord.Embed(
            title="🏓 Pong!",
            description=f"**Status:** {status}",
            colour=colour,
            timestamp=discord.utils.utcnow(),
        )
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        embed.add_field(
            name="📡 Latency",
            value=f"```WebSocket: {ws_ms}ms\nAPI:       {api_ms}ms```",
            inline=False,
        )
        embed.add_field(
            name="🖥️ CPU",
            value=f"`{bar(cpu)}` {cpu:.1f}%",
            inline=True,
        )
        embed.add_field(
            name="💾 RAM",
            value=f"`{bar(ram.percent)}` {ram.percent:.1f}%\n"
                  f"{ram.used / 1024**3:.2f} / {ram.total / 1024**3:.2f} GB",
            inline=True,
        )
        embed.add_field(
            name="🤖 Bot Memory",
            value=f"{bot_mem:.1f} MB",
            inline=True,
        )
        embed.add_field(name="⏱️ Uptime", value=uptime, inline=True)
        embed.add_field(name="🌐 Servers", value=f"{guilds:,}", inline=True)
        embed.add_field(name="👥 Users", value=f"{users:,}", inline=True)
        embed.add_field(
            name="⚙️ Versions",
            value=f"Python `{platform.python_version()}` • discord.py `{discord.__version__}`",
            inline=False,
        )
        embed.set_footer(
            text=f"Requested by {interaction.user.display_name}",
            icon_url=interaction.user.display_avatar.url,
        )

        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Ping(bot))
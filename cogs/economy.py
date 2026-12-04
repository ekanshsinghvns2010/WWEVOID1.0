import discord
from discord import app_commands
from discord.ext import commands

from config.settings import BOT_NAME, CURRENCY_EMOJI, CURRENCY_NAME, EMBED_COLOUR


class Economy(commands.Cog):
    economy = app_commands.Group(
        name="economy", description="VOID Coins and economy commands"
    )

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @economy.command(name="balance", description="Check a coin balance")
    @app_commands.describe(user="User to check (defaults to you)")
    async def balance(
        self, interaction: discord.Interaction, user: discord.User | None = None
    ):
        user = user or interaction.user

        if user.bot:
            await interaction.response.send_message(
                "Bots don't have a balance.", ephemeral=True
            )
            return

        data = await self.bot.db.get_user(user.id)
        coins = data["coins"]

        embed = discord.Embed(
            title=f"{CURRENCY_EMOJI} {user.display_name}'s Balance",
            description=f"**{coins:,}** {CURRENCY_NAME}",
            colour=EMBED_COLOUR,
            timestamp=discord.utils.utcnow(),
        )
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.set_footer(text=f"{BOT_NAME} • Economy")

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Economy(bot))
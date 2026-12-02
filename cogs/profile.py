import discord
from discord import app_commands
from discord.ext import commands


class Profile(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="profile", description="View a WWE VOID member profile")
    @app_commands.describe(member="Member to view (defaults to you)")
    @app_commands.guild_only()
    async def profile(
        self, interaction: discord.Interaction, member: discord.Member | None = None
    ):
        member = member or interaction.user

        # Temporary stats; database integration will be added later.
        cards_owned = 0
        void_coins = 0
        matches_won = 0
        level = 1
        favourite_superstar = "Not Set"
        server_rank = "Unranked"

        embed = discord.Embed(
            title=f"👑 {member.display_name}'s Profile",
            description="**WWE VOID Member Profile**\nYour legacy starts here.",
            color=discord.Color.from_rgb(128, 75, 190),
        )
        embed.set_thumbnail(url=member.display_avatar.url)

        embed.add_field(name="🃏 Cards Owned", value=f"`{cards_owned}`", inline=True)
        embed.add_field(name="💰 VOID Coins", value=f"`{void_coins}`", inline=True)
        embed.add_field(name="🏆 Matches Won", value=f"`{matches_won}`", inline=True)
        embed.add_field(name="⚡ Level", value=f"`{level}`", inline=True)
        embed.add_field(name="⭐ Favourite Superstar", value=f"`{favourite_superstar}`", inline=True)
        embed.add_field(name="📊 Server Rank", value=f"`{server_rank}`", inline=True)

        joined = (
            discord.utils.format_dt(member.joined_at, style="D")
            if member.joined_at
            else "Unknown"
        )
        embed.add_field(name="📅 Member Since", value=joined, inline=False)

        guild = interaction.guild
        embed.set_footer(
            text="WWE VOID • Profile System",
            icon_url=guild.icon.url if guild and guild.icon else None,
        )
        embed.timestamp = discord.utils.utcnow()

        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Profile(bot))
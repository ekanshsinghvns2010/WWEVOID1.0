
import discord
from discord.ext import commands


class Profile(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="profile", aliases=["pf", "me"])
    async def profile(self, ctx, member: discord.Member = None):

        member = member or ctx.author

        # Temporary profile statistics
        # Database integration will be added later.
        cards_owned = 0
        void_coins = 0
        matches_won = 0
        level = 1
        favourite_superstar = "Not Set"
        server_rank = "Unranked"

        # Profile Embed
        embed = discord.Embed(
            title=f"👑 {member.display_name}'s Profile",
            description="**WWE VOID Member Profile**\nYour legacy starts here.",
            color=discord.Color.from_rgb(128, 75, 190)
        )

        # User Avatar
        embed.set_thumbnail(url=member.display_avatar.url)

        # Player Statistics
        embed.add_field(
            name="🃏 Cards Owned",
            value=f"`{cards_owned}`",
            inline=True
        )

        embed.add_field(
            name="💰 VOID Coins",
            value=f"`{void_coins}`",
            inline=True
        )

        embed.add_field(
            name="🏆 Matches Won",
            value=f"`{matches_won}`",
            inline=True
        )

        embed.add_field(
            name="⚡ Level",
            value=f"`{level}`",
            inline=True
        )

        embed.add_field(
            name="⭐ Favourite Superstar",
            value=f"`{favourite_superstar}`",
            inline=True
        )

        embed.add_field(
            name="📊 Server Rank",
            value=f"`{server_rank}`",
            inline=True
        )

        # Membership Information
        joined_date = (
            discord.utils.format_dt(member.joined_at, style="D")
            if member.joined_at else "Unknown"
        )

        embed.add_field(
            name="📅 Member Since",
            value=joined_date,
            inline=False
        )

        # Footer
        embed.set_footer(
            text="WWE VOID • Profile System",
            icon_url=ctx.guild.icon.url if ctx.guild and ctx.guild.icon else None
        )

        embed.timestamp = discord.utils.utcnow()

        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Profile(bot))
      


import discord
import sqlite3
import json

from discord import app_commands
from discord.ext import commands


DB_PATH = "wwe_void.db"


# ==========================================
# DATABASE
# ==========================================

def get_db():
    return sqlite3.connect(DB_PATH)


def create_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                user_id INTEGER PRIMARY KEY,

                bio TEXT DEFAULT 'No bio added yet.',
                player_title TEXT DEFAULT 'Rookie',
                favourite_superstar TEXT DEFAULT 'Not Set',
                brand TEXT DEFAULT 'Not Set',
                banner_url TEXT,

                xp INTEGER DEFAULT 0,
                level INTEGER DEFAULT 1,

                cards_common INTEGER DEFAULT 0,
                cards_rare INTEGER DEFAULT 0,
                cards_epic INTEGER DEFAULT 0,
                cards_legendary INTEGER DEFAULT 0,
                cards_mythic INTEGER DEFAULT 0,

                favourite_card TEXT DEFAULT 'Not Set',
                rarest_card TEXT DEFAULT 'Not Set',

                total_matches INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                win_streak INTEGER DEFAULT 0,

                championships INTEGER DEFAULT 0,
                tournament_wins INTEGER DEFAULT 0,

                global_rank INTEGER DEFAULT 0,
                collection_rank INTEGER DEFAULT 0,

                coins_earned INTEGER DEFAULT 0,
                coins_spent INTEGER DEFAULT 0,

                achievements TEXT DEFAULT '[]'
            )
        """)
        db.commit()


def get_profile(user_id):
    with get_db() as db:
        db.row_factory = sqlite3.Row

        row = db.execute(
            "SELECT * FROM profiles WHERE user_id = ?",
            (user_id,)
        ).fetchone()

        if row is None:
            db.execute(
                "INSERT INTO profiles (user_id) VALUES (?)",
                (user_id,)
            )
            db.commit()

            row = db.execute(
                "SELECT * FROM profiles WHERE user_id = ?",
                (user_id,)
            ).fetchone()

        return dict(row)


def update_profile(user_id, updates):
    allowed = {
        "bio",
        "player_title",
        "favourite_superstar",
        "brand",
        "banner_url"
    }

    updates = {
        key: value
        for key, value in updates.items()
        if key in allowed
    }

    if not updates:
        return

    columns = ", ".join(
        f"{key} = ?" for key in updates
    )

    values = list(updates.values())
    values.append(user_id)

    with get_db() as db:
        db.execute(
            f"UPDATE profiles SET {columns} WHERE user_id = ?",
            values
        )
        db.commit()


# ==========================================
# PROFILE EMBEDS
# ==========================================

def format_rank(rank):
    return f"#{rank}" if rank > 0 else "Unranked"


def create_embed(member, data, page):

    purple = discord.Color.from_rgb(91, 55, 130)

    embed = discord.Embed(
        color=purple,
        timestamp=discord.utils.utcnow()
    )

    embed.set_author(
        name="WWE VOID  /  PLAYER PROFILE",
        icon_url=(
            member.guild.icon.url
            if isinstance(member, discord.Member)
            and member.guild.icon
            else None
        )
    )

    if data["banner_url"]:
        embed.set_image(url=data["banner_url"])

    # ======================================
    # PAGE 1 - OVERVIEW
    # ======================================

    if page == "overview":

        embed.title = member.display_name

        embed.description = (
            f"{member.mention}\n"
            f"**{data['player_title']}**\n\n"
            f"{data['bio']}"
        )

        embed.set_thumbnail(
            url=member.display_avatar.url
        )

        xp = data["xp"]
        level = data["level"]

        required_xp = max(100, level * 100)
        progress = min(xp / required_xp, 1)

        filled = int(progress * 10)
        bar = "▰" * filled + "▱" * (10 - filled)

        embed.add_field(
            name="PLAYER IDENTITY",
            value=(
                f"**Superstar:** {data['favourite_superstar']}\n"
                f"**Brand:** {data['brand']}\n"
                f"**Level:** {level}\n"
                f"**Global Rank:** {format_rank(data['global_rank'])}"
            ),
            inline=False
        )

        embed.add_field(
            name="LEVEL PROGRESS",
            value=(
                f"`{bar}`\n"
                f"`{xp:,} / {required_xp:,} XP`"
            ),
            inline=False
        )

        embed.add_field(
            name="COLLECTION RANK",
            value=format_rank(data["collection_rank"]),
            inline=True
        )

        embed.add_field(
            name="TOTAL XP",
            value=f"{xp:,}",
            inline=True
        )

    # ======================================
    # PAGE 2 - COLLECTION
    # ======================================

    elif page == "collection":

        embed.title = "CARD COLLECTION"

        rarity = (
            ("Common", data["cards_common"]),
            ("Rare", data["cards_rare"]),
            ("Epic", data["cards_epic"]),
            ("Legendary", data["cards_legendary"]),
            ("Mythic", data["cards_mythic"])
        )

        total_cards = sum(value for _, value in rarity)

        rarity_text = "\n".join(
            f"**{name}:** `{value:,}`"
            for name, value in rarity
        )

        embed.description = (
            f"Collection belonging to **{member.display_name}**"
        )

        embed.add_field(
            name=f"TOTAL CARDS  ·  {total_cards:,}",
            value=rarity_text,
            inline=True
        )

        embed.add_field(
            name="SPECIAL CARDS",
            value=(
                f"**Favourite Card**\n"
                f"{data['favourite_card']}\n\n"
                f"**Rarest Card**\n"
                f"{data['rarest_card']}"
            ),
            inline=True
        )

        embed.set_thumbnail(
            url=member.display_avatar.url
        )

    # ======================================
    # PAGE 3 - CAREER
    # ======================================

    elif page == "career":

        embed.title = "WRESTLING CAREER"

        wins = data["wins"]
        losses = data["losses"]
        total = data["total_matches"]

        win_rate = (
            wins / total * 100
            if total > 0 else 0
        )

        embed.set_thumbnail(
            url=member.display_avatar.url
        )

        embed.add_field(
            name="MATCH RECORD",
            value=(
                f"**Matches:** `{total:,}`\n"
                f"**Wins:** `{wins:,}`\n"
                f"**Losses:** `{losses:,}`\n"
                f"**Win Rate:** `{win_rate:.1f}%`\n"
                f"**Current Win Streak:** `{data['win_streak']}`"
            ),
            inline=True
        )

        embed.add_field(
            name="ACHIEVEMENTS IN THE RING",
            value=(
                f"**Championships:** `{data['championships']}`\n"
                f"**Tournament Wins:** `{data['tournament_wins']}`"
            ),
            inline=True
        )

        embed.add_field(
            name="ECONOMY HISTORY",
            value=(
                f"**Total Earned:** `{data['coins_earned']:,}`\n"
                f"**Total Spent:** `{data['coins_spent']:,}`"
            ),
            inline=False
        )

    # ======================================
    # PAGE 4 - ACHIEVEMENTS
    # ======================================

    elif page == "achievements":

        embed.title = "ACHIEVEMENT SHOWCASE"

        achievements = json.loads(
            data["achievements"] or "[]"
        )

        embed.set_thumbnail(
            url=member.display_avatar.url
        )

        if achievements:
            description = "\n".join(
                f"◆ {achievement}"
                for achievement in achievements
            )
        else:
            description = (
                "No achievements unlocked yet.\n\n"
                "Keep playing and build your legacy!"
            )

        embed.description = description

        embed.add_field(
            name="UNLOCKED ACHIEVEMENTS",
            value=f"`{len(achievements)}`",
            inline=False
        )

    embed.set_footer(
        text="WWE VOID  •  YOUR LEGACY STARTS HERE"
    )

    return embed


# ==========================================
# INTERACTIVE PROFILE VIEW
# ==========================================

class ProfileView(discord.ui.View):

    def __init__(self, member, data, owner_id):
        super().__init__(timeout=180)

        self.member = member
        self.data = data
        self.owner_id = owner_id

    async def change_page(self, interaction, page):

        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "This profile menu belongs to another user.",
                ephemeral=True
            )
            return

        embed = create_embed(
            self.member,
            self.data,
            page
        )

        await interaction.response.edit_message(
            embed=embed,
            view=self
        )

    @discord.ui.button(
        label="Overview",
        style=discord.ButtonStyle.primary,
        row=0
    )
    async def overview(self, interaction, button):
        await self.change_page(interaction, "overview")

    @discord.ui.button(
        label="Collection",
        style=discord.ButtonStyle.secondary,
        row=0
    )
    async def collection(self, interaction, button):
        await self.change_page(interaction, "collection")

    @discord.ui.button(
        label="Career",
        style=discord.ButtonStyle.secondary,
        row=0
    )
    async def career(self, interaction, button):
        await self.change_page(interaction, "career")

    @discord.ui.button(
        label="Achievements",
        style=discord.ButtonStyle.secondary,
        row=0
    )
    async def achievements(self, interaction, button):
        await self.change_page(interaction, "achievements")


# ==========================================
# PROFILE COG
# ==========================================

class Profile(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    # ======================================
    # /PROFILE
    # ======================================

    @app_commands.command(
        name="profile",
        description="View a WWE VOID player profile"
    )
    @app_commands.describe(
        member="Select a player"
    )
    async def profile(
        self,
        interaction: discord.Interaction,
        member: discord.Member = None
    ):

        member = member or interaction.user

        data = get_profile(member.id)

        view = ProfileView(
            member,
            data,
            interaction.user.id
        )

        embed = create_embed(
            member,
            data,
            "overview"
        )

        await interaction.response.send_message(
            embed=embed,
            view=view
        )

    # ======================================
    # /PROFILE-EDIT
    # ======================================

    @app_commands.command(
        name="profile-edit",
        description="Customise your WWE VOID player profile"
    )
    @app_commands.describe(
        bio="Your custom profile bio",
        player_title="Your player title",
        favourite_superstar="Your favourite WWE superstar",
        brand="Your favourite brand",
        banner="Upload your profile banner",
        remove_banner="Remove your current banner"
    )
    async def profile_edit(
        self,
        interaction: discord.Interaction,
        bio: str = None,
        player_title: str = None,
        favourite_superstar: str = None,
        brand: str = None,
        banner: discord.Attachment = None,
        remove_banner: bool = False
    ):

        updates = {}

        if bio is not None:
            if len(bio) > 160:
                await interaction.response.send_message(
                    "Bio cannot exceed 160 characters.",
                    ephemeral=True
                )
                return

            updates["bio"] = bio

        if player_title is not None:
            if len(player_title) > 40:
                await interaction.response.send_message(
                    "Player title cannot exceed 40 characters.",
                    ephemeral=True
                )
                return

            updates["player_title"] = player_title

        if favourite_superstar is not None:
            if len(favourite_superstar) > 50:
                await interaction.response.send_message(
                    "Superstar name is too long.",
                    ephemeral=True
                )
                return

            updates["favourite_superstar"] = favourite_superstar

        if brand is not None:
            if len(brand) > 30:
                await interaction.response.send_message(
                    "Brand name is too long.",
                    ephemeral=True
                )
                return

            updates["brand"] = brand

        if banner is not None:

            is_image = (
                banner.content_type is not None
                and banner.content_type.startswith("image/")
            )

            if not is_image:
                await interaction.response.send_message(
                    "Please upload a valid image.",
                    ephemeral=True
                )
                return

            if banner.size > 8 * 1024 * 1024:
                await interaction.response.send_message(
                    "Banner must be under 8 MB.",
                    ephemeral=True
                )
                return

            updates["banner_url"] = banner.url

        if remove_banner:
            updates["banner_url"] = None

        if not updates:
            await interaction.response.send_message(
                "Please provide something to update.",
                ephemeral=True
            )
            return

        get_profile(interaction.user.id)

        update_profile(
            interaction.user.id,
            updates
        )

        await interaction.response.send_message(
            "Your WWE VOID profile has been updated.",
            ephemeral=True
        )


# ==========================================
# EXTENSION SETUP
# ==========================================

async def setup(bot):

    create_database()

    await bot.add_cog(Profile(bot))
                   

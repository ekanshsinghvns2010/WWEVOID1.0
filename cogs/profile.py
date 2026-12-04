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
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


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

                coins_balance INTEGER DEFAULT 0,
                coins_earned INTEGER DEFAULT 0,
                coins_spent INTEGER DEFAULT 0,

                cards_common INTEGER DEFAULT 0,
                cards_rare INTEGER DEFAULT 0,
                cards_epic INTEGER DEFAULT 0,
                cards_legendary INTEGER DEFAULT 0,
                cards_mythic INTEGER DEFAULT 0,

                unique_cards INTEGER DEFAULT 0,
                packs_opened INTEGER DEFAULT 0,
                trades_done INTEGER DEFAULT 0,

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

                achievements TEXT DEFAULT '[]'
            )
        """)

        # Automatically migrate existing databases.
        # Existing profile information will not be deleted.

        migrations = {
            "coins_balance": "INTEGER DEFAULT 0",
            "unique_cards": "INTEGER DEFAULT 0",
            "packs_opened": "INTEGER DEFAULT 0",
            "trades_done": "INTEGER DEFAULT 0",
        }

        existing_columns = {
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(profiles)"
            ).fetchall()
        }

        for column, definition in migrations.items():
            if column not in existing_columns:
                db.execute(
                    f"ALTER TABLE profiles ADD COLUMN "
                    f"{column} {definition}"
                )

        db.commit()


def get_profile(user_id):

    with get_db() as db:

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
# HELPERS
# ==========================================

def format_rank(rank):
    return f"#{rank}" if rank > 0 else "Unranked"


def get_achievements(data):

    try:
        achievements = json.loads(
            data.get("achievements") or "[]"
        )

        if isinstance(achievements, list):
            return achievements

    except (json.JSONDecodeError, TypeError):
        pass

    return []


def get_total_cards(data):

    return sum(
        data.get(key, 0) or 0
        for key in (
            "cards_common",
            "cards_rare",
            "cards_epic",
            "cards_legendary",
            "cards_mythic"
        )
    )


def create_progress_bar(current, required, length=12):

    if required <= 0:
        return "▱" * length

    progress = min(current / required, 1)

    filled = int(progress * length)

    return (
        "▰" * filled
        + "▱" * (length - filled)
    )


# ==========================================
# PROFILE EMBEDS
# ==========================================

def create_embed(member, data, page):

    purple = discord.Color.from_rgb(91, 55, 130)

    embed = discord.Embed(
        color=purple,
        timestamp=discord.utils.utcnow()
    )

    guild = getattr(member, "guild", None)

    embed.set_author(
        name="WWE VOID  /  PLAYER PROFILE",
        icon_url=(
            guild.icon.url
            if guild and guild.icon
            else None
        )
    )

    embed.set_thumbnail(
        url=member.display_avatar.url
    )

    if data.get("banner_url"):
        embed.set_image(url=data["banner_url"])

    # ======================================
    # OVERVIEW
    # ======================================

    if page == "overview":

        xp = data["xp"]
        level = data["level"]

        required_xp = max(100, level * 100)

        bar = create_progress_bar(
            xp,
            required_xp
        )

        embed.title = f"👑 {member.display_name}"

        embed.description = (
            f"{member.mention}\n"
            f"**{data['player_title']}**\n\n"
            f"*{data['bio']}*"
        )

        embed.add_field(
            name="⭐ PLAYER IDENTITY",
            value=(
                f"**Favourite Superstar:** "
                f"{data['favourite_superstar']}\n"
                f"**Favourite Brand:** {data['brand']}\n"
                f"**Level:** `{level}`\n"
                f"**XP:** `{xp:,}`"
            ),
            inline=False
        )

        embed.add_field(
            name="📈 LEVEL PROGRESS",
            value=(
                f"`{bar}`\n"
                f"`{xp:,} / {required_xp:,} XP`"
            ),
            inline=False
        )

        embed.add_field(
            name="🪙 WALLET",
            value=f"`{data['coins_balance']:,}` Coins",
            inline=True
        )

        embed.add_field(
            name="🌍 GLOBAL RANK",
            value=format_rank(data["global_rank"]),
            inline=True
        )

        embed.add_field(
            name="🏆 COLLECTION RANK",
            value=format_rank(data["collection_rank"]),
            inline=True
        )

    # ======================================
    # COLLECTION
    # ======================================

    elif page == "collection":

        embed.title = "🃏 CARD COLLECTION"

        rarity = [
            ("⚪ Common", data["cards_common"]),
            ("🔵 Rare", data["cards_rare"]),
            ("🟣 Epic", data["cards_epic"]),
            ("🟡 Legendary", data["cards_legendary"]),
            ("🔴 Mythic", data["cards_mythic"])
        ]

        total_cards = get_total_cards(data)

        rarity_text = "\n".join(
            f"**{name}:** `{count:,}`"
            for name, count in rarity
        )

        embed.description = (
            f"Collection of **{member.display_name}**"
        )

        embed.add_field(
            name=f"📦 TOTAL CARDS · {total_cards:,}",
            value=rarity_text,
            inline=True
        )

        embed.add_field(
            name="✨ COLLECTION DETAILS",
            value=(
                f"**Unique Cards:** `{data['unique_cards']:,}`\n"
                f"**Packs Opened:** `{data['packs_opened']:,}`\n"
                f"**Trades Done:** `{data['trades_done']:,}`"
            ),
            inline=True
        )

        embed.add_field(
            name="💎 SPECIAL CARDS",
            value=(
                f"**Favourite Card**\n"
                f"{data['favourite_card']}\n\n"
                f"**Rarest Card**\n"
                f"{data['rarest_card']}"
            ),
            inline=False
        )

    # ======================================
    # STATISTICS
    # ======================================

    elif page == "statistics":

        embed.title = "📊 PLAYER STATISTICS"

        total = data["total_matches"]
        wins = data["wins"]
        losses = data["losses"]

        win_rate = (
            wins / total * 100
            if total > 0 else 0
        )

        embed.add_field(
            name="🎮 MATCH PERFORMANCE",
            value=(
                f"**Total Matches:** `{total:,}`\n"
                f"**Wins:** `{wins:,}`\n"
                f"**Losses:** `{losses:,}`\n"
                f"**Win Rate:** `{win_rate:.1f}%`\n"
                f"**Current Win Streak:** `{data['win_streak']}`"
            ),
            inline=False
        )

        embed.add_field(
            name="💰 ECONOMY",
            value=(
                f"**Current Balance:** `{data['coins_balance']:,}`\n"
                f"**Total Earned:** `{data['coins_earned']:,}`\n"
                f"**Total Spent:** `{data['coins_spent']:,}`\n"
                f"**Trades Completed:** `{data['trades_done']:,}`"
            ),
            inline=False
        )

        embed.add_field(
            name="🏅 CAREER RECORD",
            value=(
                f"**Championships:** `{data['championships']}`\n"
                f"**Tournament Wins:** `{data['tournament_wins']}`"
            ),
            inline=False
        )

    # ======================================
    # ACHIEVEMENTS
    # ======================================

    elif page == "achievements":

        embed.title = "🏅 ACHIEVEMENT SHOWCASE"

        achievements = get_achievements(data)

        if achievements:

            description = "\n".join(
                f"◆ {achievement}"
                for achievement in achievements[:25]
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

        embed.add_field(
            name="🏆 CHAMPIONSHIPS",
            value=f"`{data['championships']}`",
            inline=True
        )

        embed.add_field(
            name="🥇 TOURNAMENT WINS",
            value=f"`{data['tournament_wins']}`",
            inline=True
        )

    # ======================================
    # RANKINGS
    # ======================================

    elif page == "rankings":

        embed.title = "🌍 PLAYER RANKINGS"

        embed.description = (
            f"Rankings for **{member.display_name}**"
        )

        embed.add_field(
            name="👑 GLOBAL RANK",
            value=format_rank(data["global_rank"]),
            inline=True
        )

        embed.add_field(
            name="🃏 COLLECTION RANK",
            value=format_rank(data["collection_rank"]),
            inline=True
        )

        embed.add_field(
            name="⭐ PLAYER LEVEL",
            value=f"`{data['level']}`",
            inline=True
        )

        embed.add_field(
            name="📦 TOTAL COLLECTION",
            value=f"`{get_total_cards(data):,}` Cards",
            inline=True
        )

        embed.add_field(
            name="🏅 CHAMPIONSHIPS",
            value=f"`{data['championships']}`",
            inline=True
        )

        embed.add_field(
            name="🎖️ ACHIEVEMENTS",
            value=f"`{len(get_achievements(data))}`",
            inline=True
        )

    embed.set_footer(
        text="WWE VOID  •  YOUR LEGACY STARTS HERE"
    )

    return embed


# ==========================================
# CUSTOMIZE MODAL
# ==========================================

class CustomizeModal(discord.ui.Modal):

    def __init__(self, member, owner_id, data):

        super().__init__(
            title="Customize Your WWE VOID Profile"
        )

        self.member = member
        self.owner_id = owner_id

        self.bio = discord.ui.TextInput(
            label="Custom Bio",
            placeholder="Write something about yourself...",
            default=data["bio"] or "",
            max_length=160,
            required=False,
            style=discord.TextStyle.paragraph
        )

        self.player_title = discord.ui.TextInput(
            label="Player Title",
            default=data["player_title"] or "Rookie",
            max_length=40,
            required=False
        )

        self.favourite = discord.ui.TextInput(
            label="Favourite Superstar",
            default=data["favourite_superstar"] or "Not Set",
            max_length=50,
            required=False
        )

        self.brand = discord.ui.TextInput(
            label="Favourite Brand",
            default=data["brand"] or "Not Set",
            max_length=30,
            required=False
        )

        self.banner = discord.ui.TextInput(
            label="Banner / GIF URL",
            placeholder="Paste a direct image or GIF URL (blank removes it)",
            default=data["banner_url"] or "",
            max_length=400,
            required=False
        )

        self.add_item(self.bio)
        self.add_item(self.player_title)
        self.add_item(self.favourite)
        self.add_item(self.brand)
        self.add_item(self.banner)

    async def on_submit(self, interaction: discord.Interaction):

        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "This customization does not belong to you.",
                ephemeral=True
            )
            return

        banner_url = self.banner.value.strip()

        if banner_url and not banner_url.startswith(
            ("https://", "http://")
        ):
            await interaction.response.send_message(
                "Please enter a valid HTTP or HTTPS image/GIF URL.",
                ephemeral=True
            )
            return

        updates = {
            "bio": self.bio.value.strip() or "No bio added yet.",
            "player_title": self.player_title.value.strip() or "Rookie",
            "favourite_superstar": (
                self.favourite.value.strip() or "Not Set"
            ),
            "brand": self.brand.value.strip() or "Not Set",
            "banner_url": banner_url or None
        }

        get_profile(self.owner_id)

        update_profile(
            self.owner_id,
            updates
        )

        await interaction.response.send_message(
            "✅ Your WWE VOID profile has been customized!\n"
            "Click any profile button to refresh your profile.",
            ephemeral=True
        )


# ==========================================
# INTERACTIVE PROFILE VIEW
# ==========================================

class ProfileView(discord.ui.View):

    def __init__(self, member, owner_id):

        super().__init__(timeout=300)

        self.member = member
        self.owner_id = owner_id

    async def interaction_check(self, interaction):

        if interaction.user.id != self.owner_id:

            await interaction.response.send_message(
                "This profile menu belongs to another user.",
                ephemeral=True
            )

            return False

        return True

    async def change_page(self, interaction, page):

        # Always fetch fresh database information.
        data = get_profile(self.member.id)

        embed = create_embed(
            self.member,
            data,
            page
        )

        await interaction.response.edit_message(
            embed=embed,
            view=self
        )

    @discord.ui.button(
        label="Overview",
        emoji="🏆",
        style=discord.ButtonStyle.primary,
        row=0
    )
    async def overview(self, interaction, button):

        await self.change_page(
            interaction,
            "overview"
        )

    @discord.ui.button(
        label="Collection",
        emoji="🃏",
        style=discord.ButtonStyle.secondary,
        row=0
    )
    async def collection(self, interaction, button):

        await self.change_page(
            interaction,
            "collection"
        )

    @discord.ui.button(
        label="Statistics",
        emoji="📊",
        style=discord.ButtonStyle.secondary,
        row=0
    )
    async def statistics(self, interaction, button):

        await self.change_page(
            interaction,
            "statistics"
        )

    @discord.ui.button(
        label="Achievements",
        emoji="🏅",
        style=discord.ButtonStyle.secondary,
        row=0
    )
    async def achievements(self, interaction, button):

        await self.change_page(
            interaction,
            "achievements"
        )

    @discord.ui.button(
        label="Rankings",
        emoji="🌍",
        style=discord.ButtonStyle.secondary,
        row=0
    )
    async def rankings(self, interaction, button):

        await self.change_page(
            interaction,
            "rankings"
        )

    @discord.ui.button(
        label="Customize",
        emoji="⚙️",
        style=discord.ButtonStyle.success,
        row=1
    )
    async def customize(self, interaction, button):

        if self.member.id != interaction.user.id:

            await interaction.response.send_message(
                "You can only customize your own profile.",
                ephemeral=True
            )

            return

        data = get_profile(self.member.id)

        modal = CustomizeModal(
            self.member,
            self.owner_id,
            data
        )

        await interaction.response.send_modal(modal)

    async def on_timeout(self):

        for item in self.children:
            item.disabled = True


# ==========================================
# PROFILE COG
# ==========================================

class Profile(commands.Cog):

    def __init__(self, bot):

        self.bot = bot

    @app_commands.command(
        name="profile",
        description="View a WWE VOID player profile"
    )
    @app_commands.describe(
        member="Select a player to view their profile"
    )
    async def profile(
        self,
        interaction: discord.Interaction,
        member: discord.Member = None
    ):

        member = member or interaction.user

        data = get_profile(member.id)

        embed = create_embed(
            member,
            data,
            "overview"
        )

        view = ProfileView(
            member,
            interaction.user.id
        )

        await interaction.response.send_message(
            embed=embed,
            view=view
        )


# ==========================================
# EXTENSION SETUP
# ==========================================

async def setup(bot):

    create_database()

    await bot.add_cog(Profile(bot))
        

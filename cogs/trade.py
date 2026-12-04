import discord
import aiosqlite

from discord import app_commands
from discord.ext import commands
from pathlib import Path


DATABASE_PATH = (
    Path(__file__).resolve().parents[1]
    / "database"
    / "wwe_void.db"
)

MAX_BULK_CARDS = 20


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

async def initialize_trade_tables():

    async with aiosqlite.connect(DATABASE_PATH) as db:

        await db.execute("""
            CREATE TABLE IF NOT EXISTS trade_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                initiator_id INTEGER NOT NULL,
                recipient_id INTEGER,
                status TEXT NOT NULL DEFAULT 'draft',
                channel_id INTEGER,
                message_id INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS trade_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id INTEGER NOT NULL,
                owner_id INTEGER NOT NULL,
                user_card_id INTEGER NOT NULL,
                card_id INTEGER NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                UNIQUE(trade_id, user_card_id),

                FOREIGN KEY(trade_id)
                    REFERENCES trade_sessions(id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS trade_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                initiator_id INTEGER NOT NULL,
                recipient_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                summary TEXT,
                completed_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_trade_items_owner
            ON trade_items(owner_id)
        """)

        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_trade_status
            ON trade_sessions(status)
        """)

        await db.commit()


# ============================================================
# TRADE HELPERS
# ============================================================

async def find_active_trade(db, user_id):

    cursor = await db.execute("""
        SELECT *
        FROM trade_sessions
        WHERE status = 'pending'
        AND (initiator_id = ? OR recipient_id = ?)
        ORDER BY id DESC
        LIMIT 1
    """, (user_id, user_id))

    trade = await cursor.fetchone()

    if trade:
        return trade

    cursor = await db.execute("""
        SELECT *
        FROM trade_sessions
        WHERE status = 'draft'
        AND initiator_id = ?
        ORDER BY id DESC
        LIMIT 1
    """, (user_id,))

    return await cursor.fetchone()


async def get_trade_cards(db, trade_id, owner_id):

    cursor = await db.execute("""
        SELECT
            ti.user_card_id,
            ti.card_id,
            c.superstar_name,
            c.rarity,
            c.brand
        FROM trade_items ti
        JOIN cards c ON c.card_id = ti.card_id
        WHERE ti.trade_id = ?
        AND ti.owner_id = ?
        ORDER BY ti.id
    """, (trade_id, owner_id))

    return await cursor.fetchall()


async def create_history(
    db,
    trade,
    status,
    summary
):

    await db.execute("""
        INSERT INTO trade_history (
            trade_id,
            guild_id,
            initiator_id,
            recipient_id,
            status,
            summary
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        trade["id"],
        trade["guild_id"],
        trade["initiator_id"],
        trade["recipient_id"],
        status,
        summary
    ))


async def build_trade_embed(db, trade):

    initiator_cards = await get_trade_cards(
        db, trade["id"], trade["initiator_id"]
    )

    recipient_cards = []

    if trade["recipient_id"]:
        recipient_cards = await get_trade_cards(
            db, trade["id"], trade["recipient_id"]
        )

    embed = discord.Embed(
        title="WWE VOID | TRADE CENTER",
        description=(
            f"Trade ID: `#{trade['id']}`\n"
            f"Status: **{trade['status'].upper()}**"
        ),
        color=discord.Color.from_rgb(110, 65, 200)
    )

    def format_cards(cards):

        if not cards:
            return "*No cards added yet.*"

        lines = []

        for card in cards[:15]:
            lines.append(
                f"**{card['superstar_name']}**\n"
                f"ID: `{card['card_id']}` | "
                f"{card['rarity']} | {card['brand']}"
            )

        if len(cards) > 15:
            lines.append(
                f"*And {len(cards) - 15} more cards...*"
            )

        return "\n\n".join(lines)

    embed.add_field(
        name="OFFER FROM INITIATOR",
        value=format_cards(initiator_cards),
        inline=False
    )

    embed.add_field(
        name="OFFER FROM RECIPIENT",
        value=format_cards(recipient_cards),
        inline=False
    )

    embed.set_footer(
        text="WWE VOID • Superstar Trading System"
    )

    return embed


# ============================================================
# TRADE CONFIRMATION VIEW
# ============================================================

class TradeConfirmView(discord.ui.View):

    def __init__(self, cog, trade_id):

        super().__init__(timeout=86400)

        self.cog = cog
        self.trade_id = trade_id

    @discord.ui.button(
        label="Accept Trade",
        style=discord.ButtonStyle.success,
        emoji="🤝"
    )
    async def accept_trade(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):

        if interaction.guild_id is None:
            await interaction.response.send_message(
                "Trading is only available in servers.",
                ephemeral=True
            )
            return

        result = await self.cog.complete_trade(
            self.trade_id,
            interaction.user.id
        )

        if result is None:
            await interaction.response.send_message(
                "This trade cannot be accepted. "
                "Check the trade status and card ownership.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title="TRADE COMPLETED!",
            description=(
                f"Trade `#{self.trade_id}` has been completed.\n\n"
                "Both inventories have been updated successfully."
            ),
            color=discord.Color.green()
        )

        embed.add_field(
            name="Exchange Summary",
            value=result[:1000],
            inline=False
        )

        await interaction.response.edit_message(
            embed=embed,
            view=None
        )

    @discord.ui.button(
        label="Reject Trade",
        style=discord.ButtonStyle.danger,
        emoji="❌"
    )
    async def reject_trade(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):

        if interaction.guild_id is None:
            await interaction.response.send_message(
                "Trading is only available in servers.",
                ephemeral=True
            )
            return

        success = await self.cog.reject_trade(
            self.trade_id,
            interaction.user.id
        )

        if not success:
            await interaction.response.send_message(
                "You cannot reject this trade.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title="TRADE REJECTED",
            description=(
                f"Trade `#{self.trade_id}` was rejected."
            ),
            color=discord.Color.red()
        )

        await interaction.response.edit_message(
            embed=embed,
            view=None
        )


# ============================================================
# TRADE COG
# ============================================================

class Trade(commands.Cog):

    trade = app_commands.Group(
        name="trade",
        description="WWE VOID superstar trading system"
    )

    bulk = app_commands.Group(
        name="bulk",
        description="Bulk trade operations"
    )

    def __init__(self, bot):

        self.bot = bot

    async def cog_load(self):

        await initialize_trade_tables()

    # --------------------------------------------------------
    # GUILD CHECK
    # --------------------------------------------------------

    async def guild_check(self, interaction):

        if interaction.guild_id is None:

            await interaction.response.send_message(
                "Trade commands can only be used in a server.",
                ephemeral=True
            )

            return False

        return True

    # --------------------------------------------------------
    # ADD SINGLE CARD
    # --------------------------------------------------------

    @trade.command(
        name="add",
        description="Add a superstar card to your trade offer"
    )
    @app_commands.describe(
        card_id="The card ID from your collection"
    )
    async def add(
        self,
        interaction: discord.Interaction,
        card_id: int
    ):

        if not await self.guild_check(interaction):
            return

        await interaction.response.defer(ephemeral=True)

        try:

            async with aiosqlite.connect(
                DATABASE_PATH,
                isolation_level=None
            ) as db:

                db.row_factory = aiosqlite.Row

                await db.execute("BEGIN IMMEDIATE")

                trade = await find_active_trade(
                    db, interaction.user.id
                )

                if not trade:

                    cursor = await db.execute("""
                        INSERT INTO trade_sessions (
                            guild_id,
                            initiator_id,
                            status
                        )
                        VALUES (?, ?, 'draft')
                    """, (
                        interaction.guild_id,
                        interaction.user.id
                    ))

                    trade_id = cursor.lastrowid

                else:

                    trade_id = trade["id"]

                cursor = await db.execute("""
                    SELECT
                        uc.id,
                        uc.card_id,
                        c.superstar_name,
                        c.rarity,
                        c.brand
                    FROM user_cards uc
                    JOIN cards c ON c.card_id = uc.card_id
                    WHERE uc.user_id = ?
                    AND uc.card_id = ?
                    AND NOT EXISTS (
                        SELECT 1
                        FROM trade_items ti
                        JOIN trade_sessions ts
                            ON ts.id = ti.trade_id
                        WHERE ti.user_card_id = uc.id
                        AND ts.status IN ('draft', 'pending')
                    )
                    ORDER BY uc.id
                    LIMIT 1
                """, (
                    interaction.user.id,
                    card_id
                ))

                card = await cursor.fetchone()

                if not card:

                    await db.rollback()

                    await interaction.followup.send(
                        "You don't own an available copy of this card, "
                        "or it is already locked in another trade.",
                        ephemeral=True
                    )
                    return

                await db.execute("""
                    INSERT INTO trade_items (
                        trade_id,
                        owner_id,
                        user_card_id,
                        card_id
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    trade_id,
                    interaction.user.id,
                    card["id"],
                    card["card_id"]
                ))

                await db.commit()

            await interaction.followup.send(
                f"Successfully added **{card['superstar_name']}** "
                f"(`{card_id}`) to Trade `#{trade_id}`.",
                ephemeral=True
            )

        except Exception as error:

            await interaction.followup.send(
                f"Trade error: `{type(error).__name__}`",
                ephemeral=True
            )

            raise

    # --------------------------------------------------------
    # BULK ADD
    # --------------------------------------------------------

    @bulk.command(
        name="add",
        description="Add multiple cards to your trade offer"
    )
    @app_commands.describe(
        card_ids="Comma-separated card IDs (e.g. 12,13,14)"
    )
    async def bulk_add(
        self,
        interaction: discord.Interaction,
        card_ids: str
    ):

        if not await self.guild_check(interaction):
            return

        try:

            ids = [
                int(value.strip())
                for value in card_ids.split(",")
                if value.strip()
            ]

            if not ids:
                raise ValueError

            if len(ids) > MAX_BULK_CARDS:

                await interaction.response.send_message(
                    f"Maximum {MAX_BULK_CARDS} cards per bulk request.",
                    ephemeral=True
                )
                return

            if any(card_id <= 0 for card_id in ids):
                raise ValueError

        except ValueError:

            await interaction.response.send_message(
                "Invalid card IDs. Example: `12,13,14`",
                ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        try:

            async with aiosqlite.connect(
                DATABASE_PATH,
                isolation_level=None
            ) as db:

                db.row_factory = aiosqlite.Row

                await db.execute("BEGIN IMMEDIATE")

                trade = await find_active_trade(
                    db, interaction.user.id
                )

                if not trade:

                    cursor = await db.execute("""
                        INSERT INTO trade_sessions (
                            guild_id,
                            initiator_id,
                            status
                        )
                        VALUES (?, ?, 'draft')
                    """, (
                        interaction.guild_id,
                        interaction.user.id
                    ))

                    trade_id = cursor.lastrowid

                else:

                    trade_id = trade["id"]

                added = []
                failed = []

                for card_id in ids:

                    cursor = await db.execute("""
                        SELECT uc.id, uc.card_id,
                               c.superstar_name
                        FROM user_cards uc
                        JOIN cards c ON c.card_id = uc.card_id
                        WHERE uc.user_id = ?
                        AND uc.card_id = ?
                        AND NOT EXISTS (
                            SELECT 1
                            FROM trade_items ti
                            JOIN trade_sessions ts
                                ON ts.id = ti.trade_id
                            WHERE ti.user_card_id = uc.id
                            AND ts.status IN ('draft', 'pending')
                        )
                        ORDER BY uc.id
                        LIMIT 1
                    """, (
                        interaction.user.id,
                        card_id
                    ))

                    card = await cursor.fetchone()

                    if not card:

                        failed.append(card_id)
                        continue

                    await db.execute("""
                        INSERT INTO trade_items (
                            trade_id,
                            owner_id,
                            user_card_id,
                            card_id
                        )
                        VALUES (?, ?, ?, ?)
                    """, (
                        trade_id,
                        interaction.user.id,
                        card["id"],
                        card["card_id"]
                    ))

                    added.append(card["superstar_name"])

                if not added:

                    await db.rollback()

                    await interaction.followup.send(
                        "No available cards were found.",
                        ephemeral=True
                    )
                    return

                await db.commit()

            embed = discord.Embed(
                title="BULK TRADE ADD",
                color=discord.Color.purple()
            )

            embed.add_field(
                name="Successfully Added",
                value="\n".join(added)[:1000],
                inline=False
            )

            embed.add_field(
                name="Unavailable IDs",
                value=(
                    ", ".join(map(str, failed))
                    if failed else "None"
                ),
                inline=False
            )

            embed.set_footer(
                text=f"Trade #{trade_id}"
            )

            await interaction.followup.send(
                embed=embed,
                ephemeral=True
            )

        except Exception as error:

            await interaction.followup.send(
                f"Bulk trade error: `{type(error).__name__}`",
                ephemeral=True
            )

            raise

    # --------------------------------------------------------
    # BEGIN TRADE
    # --------------------------------------------------------

    @trade.command(
        name="begin",
        description="Send your trade offer to another user"
    )
    async def begin(
        self,
        interaction: discord.Interaction,
        user: discord.Member
    ):

        if not await self.guild_check(interaction):
            return

        if user.bot or user.id == interaction.user.id:

            await interaction.response.send_message(
                "Invalid trade partner.",
                ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        async with aiosqlite.connect(
            DATABASE_PATH,
            isolation_level=None
        ) as db:

            db.row_factory = aiosqlite.Row

            await db.execute("BEGIN IMMEDIATE")

            trade = await find_active_trade(
                db, interaction.user.id
            )

            if not trade or trade["status"] != "draft":

                await db.rollback()

                await interaction.followup.send(
                    "Create a trade offer first using `/trade add`.",
                    ephemeral=True
                )
                return

            if trade["guild_id"] != interaction.guild_id:

                await db.rollback()

                await interaction.followup.send(
                   

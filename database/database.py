import re
import unicodedata
from pathlib import Path

import aiosqlite

from config.settings import RARITY_BY_RANK
from database.wrestlers import WRESTLERS

DB_PATH = Path("database/void.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    coins INTEGER NOT NULL DEFAULT 0,
    xp INTEGER NOT NULL DEFAULT 0,
    favourite_dex_id TEXT
);

CREATE TABLE IF NOT EXISTS cards (
    instance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL,
    dex_id TEXT NOT NULL,
    attack_bonus INTEGER NOT NULL DEFAULT 0,
    health_bonus INTEGER NOT NULL DEFAULT 0,
    guild_id INTEGER,
    caught_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_cards_owner ON cards(owner_id);

CREATE TABLE IF NOT EXISTS guild_settings (
    guild_id INTEGER PRIMARY KEY,
    spawn_channel_id INTEGER
);
"""


def slugify(name: str) -> str:
    """'Bret Hart' -> 'bret-hart' (accents and symbols stripped)."""
    ascii_name = (
        unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    )
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


def rarity_for_rank(rank: float) -> str:
    for max_rank, rarity in RARITY_BY_RANK:
        if rank <= max_rank:
            return rarity
    return "common"


def build_dex() -> dict[str, dict]:
    dex: dict[str, dict] = {}
    for i, row in enumerate(WRESTLERS, start=1):
        if len(row) != 6:
            raise ValueError(f"wrestlers.py entry #{i} needs 6 values, got: {row}")
        name, title, rank, attack, health, bio = row
        dex_id = slugify(name)
        if dex_id in dex:
            raise ValueError(f"Duplicate wrestler '{name}' (id '{dex_id}')")
        dex[dex_id] = {
            "id": dex_id,
            "name": name,
            "title": title,
            "rank": rank,
            "rarity": rarity_for_rank(rank),
            "attack": attack,
            "health": health,
            "bio": bio,
            "image": f"assets/superstars/{dex_id}.png",
        }
    return dex


class Database:
    def __init__(self, path: Path = DB_PATH):
        self.path = path
        self.conn: aiosqlite.Connection | None = None
        self.dex: dict[str, dict] = {}

    async def connect(self) -> None:
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.executescript(SCHEMA)
        await self.conn.commit()
        self.dex = build_dex()

    async def close(self) -> None:
        if self.conn:
            await self.conn.close()

    # ---------- users ----------
    async def ensure_user(self, user_id: int) -> None:
        await self.conn.execute(
            "INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,)
        )
        await self.conn.commit()

    async def get_user(self, user_id: int) -> aiosqlite.Row:
        await self.ensure_user(user_id)
        async with self.conn.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ) as cur:
            return await cur.fetchone()

    async def add_coins(self, user_id: int, amount: int) -> None:
        await self.ensure_user(user_id)
        await self.conn.execute(
            "UPDATE users SET coins = coins + ? WHERE user_id = ?", (amount, user_id)
        )
        await self.conn.commit()

    # ---------- cards ----------
    async def add_card(
        self,
        owner_id: int,
        dex_id: str,
        guild_id: int | None = None,
        attack_bonus: int = 0,
        health_bonus: int = 0,
    ) -> int:
        await self.ensure_user(owner_id)
        cur = await self.conn.execute(
            "INSERT INTO cards (owner_id, dex_id, attack_bonus, health_bonus, guild_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (owner_id, dex_id, attack_bonus, health_bonus, guild_id),
        )
        await self.conn.commit()
        return cur.lastrowid

    async def get_cards(self, owner_id: int) -> list[aiosqlite.Row]:
        async with self.conn.execute(
            "SELECT * FROM cards WHERE owner_id = ? ORDER BY instance_id DESC",
            (owner_id,),
        ) as cur:
            return await cur.fetchall()

    async def count_cards(self, owner_id: int) -> int:
        async with self.conn.execute(
            "SELECT COUNT(*) FROM cards WHERE owner_id = ?", (owner_id,)
        ) as cur:
            return (await cur.fetchone())[0]

    # ---------- guild settings ----------
    async def set_spawn_channel(self, guild_id: int, channel_id: int) -> None:
        await self.conn.execute(
            "INSERT INTO guild_settings (guild_id, spawn_channel_id) VALUES (?, ?) "
            "ON CONFLICT(guild_id) DO UPDATE SET spawn_channel_id = excluded.spawn_channel_id",
            (guild_id, channel_id),
        )
        await self.conn.commit()

    async def get_spawn_channel(self, guild_id: int) -> int | None:
        async with self.conn.execute(
            "SELECT spawn_channel_id FROM guild_settings WHERE guild_id = ?",
            (guild_id,),
        ) as cur:
            row = await cur.fetchone()
            return row["spawn_channel_id"] if row else None
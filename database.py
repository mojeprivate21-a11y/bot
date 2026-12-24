import aiosqlite
from pathlib import Path

DB_PATH = Path("data/bot.db")


async def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS admin_stats (
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                daily_percent INTEGER NOT NULL DEFAULT 0,
                weekly_points INTEGER NOT NULL DEFAULT 0,
                messages_count INTEGER NOT NULL DEFAULT 0,
                tickets_closed INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (guild_id, user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                guild_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                owner_id INTEGER NOT NULL,
                category_key TEXT NOT NULL,
                claimed_by INTEGER,
                messages_count INTEGER NOT NULL DEFAULT 0,
                transcript TEXT NOT NULL DEFAULT '',
                PRIMARY KEY (guild_id, channel_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS suggestion_votes (
                guild_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                vote TEXT NOT NULL,
                PRIMARY KEY (guild_id, message_id, user_id)
            )
        """)
        await db.commit()


async def add_admin_activity(
    guild_id: int, user_id: int, pct: int, pts: int, msg_inc: int = 0, ticket_inc: int = 0
) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO admin_stats (guild_id, user_id, daily_percent, weekly_points, messages_count, tickets_closed)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(guild_id, user_id) DO UPDATE SET
                daily_percent = daily_percent + excluded.daily_percent,
                weekly_points = weekly_points + excluded.weekly_points,
                messages_count = messages_count + excluded.messages_count,
                tickets_closed = tickets_closed + excluded.tickets_closed
        """, (guild_id, user_id, pct, pts, msg_inc, ticket_inc))
        await db.commit()


async def reset_daily_percents() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE admin_stats SET daily_percent = 0")
        await db.commit()


async def reset_weekly_points() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE admin_stats SET weekly_points = 0")
        await db.commit()
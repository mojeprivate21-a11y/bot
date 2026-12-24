import datetime
import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiosqlite
import database


class StatsTopCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.midnight_reset.start()

    def cog_unload(self) -> None:
        self.midnight_reset.cancel()

    @tasks.loop(minutes=1)
    async def midnight_reset(self) -> None:
        now = datetime.datetime.now()
        if now.hour == 0 and now.minute == 0:
            await database.reset_daily_percents()
            if now.weekday() == 6:
                await database.reset_weekly_points()

    @app_commands.command(name="topka", description="TOP 3 administracji na tym serwerze")
    async def top(self, interaction: discord.Interaction) -> None:
        if not interaction.guild_id:
            return
        async with aiosqlite.connect(database.DB_PATH) as db:
            cur = await db.execute(
                "SELECT user_id, daily_percent, weekly_points FROM admin_stats "
                "WHERE guild_id = ? ORDER BY weekly_points DESC LIMIT 3",
                (interaction.guild_id,),
            )
            rows = await cur.fetchall()

        medals = ["🥇", "🥈", "🥉"]
        lines = [f"{medals[i]} <@{uid}> — **{pts} pkt** ({pct}%)" for i, (uid, pct, pts) in enumerate(rows)]
        embed = discord.Embed(
            title="TOP 3 Administracji",
            description="\n".join(lines) or "Brak danych.",
            color=discord.Color.gold(),
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="statystyki", description="Statystyki aktywności administratora")
    async def stats(self, interaction: discord.Interaction, member: discord.Member | None = None) -> None:
        if not interaction.guild_id:
            return
        target = member or interaction.user
        async with aiosqlite.connect(database.DB_PATH) as db:
            cur = await db.execute(
                "SELECT daily_percent, weekly_points, messages_count, tickets_closed "
                "FROM admin_stats WHERE guild_id = ? AND user_id = ?",
                (interaction.guild_id, target.id),
            )
            row = await cur.fetchone()
        pct, pts, msgs, tickets = row or (0, 0, 0, 0)
        embed = discord.Embed(title=f"Statystyki — {target.display_name}", color=discord.Color.blurple())
        embed.add_field(name="Procenty (dziś)", value=f"{pct}%")
        embed.add_field(name="Punkty (tydzień)", value=str(pts))
        embed.add_field(name="Wiadomości", value=str(msgs))
        embed.add_field(name="Zamknięte tickety", value=str(tickets))
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(StatsTopCog(bot))
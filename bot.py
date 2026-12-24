import asyncio
import discord
from discord.ext import commands
import config
import database

COGS = [
    "cogs.verification",
    "cogs.results",
    "cogs.tickets",
    "cogs.stats_top",
    "cogs.suggestions",
    "cogs.changes_ads",
    "cogs.logs",
    "cogs.media",
    "cogs.automod",
]


class ServerBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        intents.moderation = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self) -> None:
        await database.init_db()
        for cog in COGS:
            await self.load_extension(cog)
        if config.GUILD_IDS:
            for gid in config.GUILD_IDS:
                guild = discord.Object(id=gid)
                self.tree.copy_global_to(guild=guild)
                await self.tree.sync(guild=guild)
        else:
            await self.tree.sync()


async def main() -> None:
    if not config.TOKEN:
        raise RuntimeError("Brak DISCORD_TOKEN w zmiennych środowiskowych.")
    bot = ServerBot()
    async with bot:
        await bot.start(config.TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
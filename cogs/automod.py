import datetime
import discord
from discord.ext import commands
import config


class AutoModCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild or not isinstance(message.author, discord.Member):
            return
        content = message.content.lower()

        if any(dom in content for dom in config.BLOCKED_DOMAINS):
            await message.delete()
            await message.channel.send(f"{message.author.mention} linki i domeny są zablokowane.", delete_after=5)
            return

        if any(word in content for word in config.BANNED_WORDS):
            await message.delete()
            until = discord.utils.utcnow() + datetime.timedelta(minutes=config.MUTE_MINUTES_ON_SWEAR)
            try:
                await message.author.timeout(until, reason="Przekleństwo (AutoMod)")
            except discord.Forbidden:
                pass
            await message.channel.send(
                f"{message.author.mention} otrzymał mute na {config.MUTE_MINUTES_ON_SWEAR} min za przekleństwo.",
                delete_after=6,
            )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AutoModCog(bot))
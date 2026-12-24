import discord
from discord.ext import commands
import config


class LogsCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def send_log(self, guild: discord.Guild, embed: discord.Embed) -> None:
        cfg = config.get_guild_cfg(guild.id)
        ch = guild.get_channel(cfg["logs_channel_id"])
        if isinstance(ch, discord.TextChannel):
            await ch.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        embed = discord.Embed(title="Dołączenie", description=f"{member.mention} wszedł na serwer.", color=discord.Color.green())
        await self.send_log(member.guild, embed)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member) -> None:
        added = [r.mention for r in after.roles if r not in before.roles]
        removed = [r.mention for r in before.roles if r not in after.roles]
        if added or removed:
            embed = discord.Embed(title="Zmiana ról", color=discord.Color.blurple())
            embed.add_field(name="Użytkownik", value=after.mention, inline=False)
            if added:
                embed.add_field(name="Dodano", value=", ".join(added), inline=False)
            if removed:
                embed.add_field(name="Odebrano", value=", ".join(removed), inline=False)
            await self.send_log(after.guild, embed)

        if before.timed_out_until != after.timed_out_until and after.timed_out_until:
            embed = discord.Embed(title="Przerwa (Timeout)", color=discord.Color.orange())
            embed.add_field(name="Użytkownik", value=after.mention)
            embed.add_field(name="Do", value=discord.utils.format_dt(after.timed_out_until, style="F"))
            await self.send_log(after.guild, embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if before.author.bot or not before.guild or before.content == after.content:
            return
        embed = discord.Embed(title="Edytowano wiadomość", color=discord.Color.yellow())
        embed.add_field(name="Przed", value=before.content[:1000] or "-", inline=False)
        embed.add_field(name="Po", value=after.content[:1000] or "-", inline=False)
        await self.send_log(before.guild, embed)

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return
        embed = discord.Embed(title="Usunięto wiadomość", description=message.content[:1500] or "-", color=discord.Color.red())
        embed.set_author(name=str(message.author))
        await self.send_log(message.guild, embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        embed = discord.Embed(title="Wyjście / Wyrzucenie", description=f"{member} opuścił serwer.", color=discord.Color.dark_grey())
        await self.send_log(member.guild, embed)

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User) -> None:
        embed = discord.Embed(title="Ban", description=f"{user} został zbanowany.", color=discord.Color.dark_red())
        await self.send_log(guild, embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(LogsCog(bot))
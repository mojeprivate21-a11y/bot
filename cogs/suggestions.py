import discord
from discord.ext import commands
import aiosqlite
import config
import database


class VoteView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    async def _vote(self, interaction: discord.Interaction, kind: str) -> None:
        if not interaction.guild_id or not interaction.message:
            return
        guild_id = interaction.guild_id
        msg_id = interaction.message.id
        async with aiosqlite.connect(database.DB_PATH) as db:
            await db.execute(
                "INSERT INTO suggestion_votes (guild_id, message_id, user_id, vote) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(guild_id, message_id, user_id) DO UPDATE SET vote = excluded.vote",
                (guild_id, msg_id, interaction.user.id, kind),
            )
            await db.commit()
            cur = await db.execute(
                "SELECT SUM(CASE WHEN vote='up' THEN 1 ELSE 0 END), SUM(CASE WHEN vote='down' THEN 1 ELSE 0 END) "
                "FROM suggestion_votes WHERE guild_id = ? AND message_id = ?",
                (guild_id, msg_id),
            )
            up, down = await cur.fetchone()

        embed = interaction.message.embeds[0]
        embed.set_footer(text=f"👍 {up or 0}  |  👎 {down or 0}")
        await interaction.response.edit_message(embed=embed)

    @discord.ui.button(label="👍 0", style=discord.ButtonStyle.green, custom_id="sug_up")
    async def up(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._vote(interaction, "up")

    @discord.ui.button(label="👎 0", style=discord.ButtonStyle.red, custom_id="sug_down")
    async def down(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._vote(interaction, "down")


class SuggestionsCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.bot.add_view(VoteView())

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return
        cfg = config.get_guild_cfg(message.guild.id)
        if message.channel.id != cfg["suggestions_channel_id"]:
            return
        await message.delete()
        embed = discord.Embed(description=message.content, color=discord.Color.blurple())
        embed.set_author(name=message.author.display_name, icon_url=message.author.display_avatar.url)
        embed.set_footer(text="👍 0  |  👎 0")
        await message.channel.send(embed=embed, view=VoteView())


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(SuggestionsCog(bot))
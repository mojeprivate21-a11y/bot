import discord
from discord import app_commands
from discord.ext import commands
import config


class ResultsCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    wynik_group = app_commands.Group(name="wynik", description="Wyniki rekrutacji")

    @wynik_group.command(name="przyjmij", description="Ogłoś przejście gracza do 2 etapu")
    @app_commands.describe(nick_gracza="Nick gracza")
    @app_commands.checks.has_permissions(administrator=True)
    async def accept(self, interaction: discord.Interaction, nick_gracza: str) -> None:
        if not interaction.guild:
            return
        cfg = config.get_guild_cfg(interaction.guild.id)
        channel = interaction.guild.get_channel(cfg["results_channel_id"])
        embed = discord.Embed(
            title="Wynik rekrutacji",
            description=(
                f"**{nick_gracza}** — Gratulacje przeszłeś do drugiego etapu rekrutacji "
                f"stwórz ticket i umów się na 2 etap."
            ),
            color=discord.Color.green(),
        )
        if channel:
            await channel.send(embed=embed)
        await interaction.response.send_message("Opublikowano wynik.", ephemeral=True)

    @wynik_group.command(name="odrzuć", description="Ogłoś odrzucenie gracza w rekrutacji")
    @app_commands.describe(nick_gracza="Nick osoby odrzuconej")
    @app_commands.checks.has_permissions(administrator=True)
    async def reject(self, interaction: discord.Interaction, nick_gracza: str) -> None:
        if not interaction.guild:
            return
        cfg = config.get_guild_cfg(interaction.guild.id)
        channel = interaction.guild.get_channel(cfg["results_channel_id"])
        embed = discord.Embed(
            title="Wynik rekrutacji",
            description=(
                f"**{nick_gracza}** — Niestety nie dostałeś się na 2 etap rekrutacji, "
                f"możesz spróbować następny raz za tydzień."
            ),
            color=discord.Color.red(),
        )
        if channel:
            await channel.send(embed=embed)
        await interaction.response.send_message("Opublikowano wynik.", ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ResultsCog(bot))
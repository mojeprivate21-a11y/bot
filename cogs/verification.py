import random
import discord
from discord.ext import commands
import config


class QuizModal(discord.ui.Modal, title="Weryfikacja — Quiz"):
    def __init__(self, expected: int, question_label: str) -> None:
        super().__init__()
        self.expected = expected
        self.answer = discord.ui.TextInput(
            label=question_label,
            placeholder="Wpisz wynik liczbowy",
            required=True,
            max_length=6,
        )
        self.add_item(self.answer)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return
        try:
            val = int(self.answer.value.strip())
        except ValueError:
            await interaction.response.send_message("Podaj poprawną liczbę.", ephemeral=True)
            return

        if val != self.expected:
            await interaction.response.send_message("Zła odpowiedź. Spróbuj ponownie.", ephemeral=True)
            return

        cfg = config.get_guild_cfg(interaction.guild.id)
        role = interaction.guild.get_role(cfg["player_role_id"])
        if not role:
            await interaction.response.send_message("Nie znaleziono roli Gracza na tym serwerze.", ephemeral=True)
            return

        await interaction.user.add_roles(role, reason="Poprawna weryfikacja quizem")
        await interaction.response.send_message(
            f"Weryfikacja zakończona! Nadano rolę {role.mention}.", ephemeral=True
        )


class VerifyView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label="Zweryfikuj się", style=discord.ButtonStyle.green, custom_id="verify_btn")
    async def verify_btn(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        a, b = random.randint(2, 12), random.randint(2, 12)
        modal = QuizModal(expected=a + b, question_label=f"Ile to jest {a} + {b}?")
        await interaction.response.send_modal(modal)


class VerificationCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.bot.add_view(VerifyView())

    @commands.command(name="panel_weryfikacji")
    @commands.has_permissions(administrator=True)
    async def verify_panel(self, ctx: commands.Context) -> None:
        if not ctx.guild:
            return
        cfg = config.get_guild_cfg(ctx.guild.id)
        channel = ctx.guild.get_channel(cfg["verify_channel_id"]) or ctx.channel
        embed = discord.Embed(
            title="Weryfikacja serwera",
            description="Kliknij **Zweryfikuj się** i rozwiąż krótki quiz matematyczny, aby otrzymać rangę **Gracz**.",
            color=discord.Color.blurple(),
        )
        await channel.send(embed=embed, view=VerifyView())
        await ctx.reply("Wysłano panel weryfikacji.", delete_after=5)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VerificationCog(bot))
import io
from pathlib import Path
import discord
from discord import app_commands
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont


class ChangesModal(discord.ui.Modal, title="Wprowadzone zmiany"):
    changes = discord.ui.TextInput(label="Lista zmian", style=discord.TextStyle.paragraph, required=True)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        embed = discord.Embed(title="Changelog", description=self.changes.value, color=discord.Color.teal())
        await interaction.response.send_message(embed=embed)


class ChangesAdsCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="zmiany", description="Otwórz formularz zmian")
    async def changes(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(ChangesModal())

    @app_commands.command(name="ogloszenia", description="Wyślij ogłoszenie z obrazem (czcionka + opcjonalny obraz)")
    @app_commands.describe(tekst="Treść ogłoszenia", rozmiar_czcionki="Rozmiar czcionki (24-72)", obraz="Opcjonalny obraz tła")
    async def ads(
        self,
        interaction: discord.Interaction,
        tekst: str,
        rozmiar_czcionki: int = 40,
        obraz: discord.Attachment | None = None,
    ) -> None:
        await interaction.response.defer()
        size = max(24, min(72, rozmiar_czcionki))
        font_path = Path("assets/font.ttf")
        font = ImageFont.truetype(str(font_path), size) if font_path.exists() else ImageFont.load_default()

        if obraz:
            raw = await obraz.read()
            img = Image.open(io.BytesIO(raw)).convert("RGBA").resize((1200, 630))
        else:
            img = Image.new("RGBA", (1200, 630), (24, 26, 32, 255))

        draw = ImageDraw.Draw(img)
        draw.multiline_text((60, 60), tekst, fill=(255, 255, 255, 255), font=font, spacing=12)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        await interaction.followup.send(file=discord.File(buf, filename="ogloszenie.png"))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ChangesAdsCog(bot))
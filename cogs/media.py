import discord
from discord import app_commands
from discord.ext import commands
import config


class MediaApplicationModal(discord.ui.Modal, title="Podanie na Media"):
    stats = discord.ui.TextInput(
        label="Statystyki (TikTok/Shorts/Stream)",
        style=discord.TextStyle.paragraph,
        required=True,
    )

    async def on_submit(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if not guild:
            return
        cfg = config.get_guild_cfg(guild.id)
        cat = guild.get_channel(cfg["media_recruit_category_id"])
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        }
        ch = await guild.create_text_channel(
            name=f"media-{interaction.user.name}"[:90],
            category=cat if isinstance(cat, discord.CategoryChannel) else None,
            overwrites=overwrites,
        )
        embed = discord.Embed(title="Podanie na Media", description=self.stats.value, color=discord.Color.purple())
        await ch.send(content=interaction.user.mention, embed=embed, view=MediaManageView(interaction.user.id))
        await interaction.response.send_message(f"Utworzono kanał podania: {ch.mention}", ephemeral=True)


class MediaApplyView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label="Złóż podanie", style=discord.ButtonStyle.green, custom_id="media_apply_btn")
    async def apply(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_modal(MediaApplicationModal())


class MediaManageView(discord.ui.View):
    def __init__(self, target_id: int) -> None:
        super().__init__(timeout=None)
        self.target_id = target_id

    async def _shift_role(self, interaction: discord.Interaction, direction: int) -> None:
        guild = interaction.guild
        if not guild:
            return
        member = guild.get_member(self.target_id)
        if not member:
            await interaction.response.send_message("Nie znaleziono użytkownika.", ephemeral=True)
            return

        cfg = config.get_guild_cfg(guild.id)
        roles_order: list[int] = cfg["media_roles_order"]
        media_channels: dict[str, int] = cfg["media_channels"]

        current_idx = -1
        for i, rid in enumerate(roles_order):
            if any(r.id == rid for r in member.roles):
                current_idx = i

        if direction > 0:
            new_idx = 0 if current_idx == -1 else min(len(roles_order) - 1, current_idx + 1)
        else:
            if current_idx <= 0:
                await interaction.response.send_message("Brak niższej rangi Media do degradacji.", ephemeral=True)
                return
            new_idx = current_idx - 1

        for rid in roles_order:
            role = guild.get_role(rid)
            if role and role in member.roles:
                await member.remove_roles(role)

        new_role = guild.get_role(roles_order[new_idx])
        if new_role:
            await member.add_roles(new_role)

        tier_keys = ["minimedie", "media", "tworca"]
        target_ch = guild.get_channel(media_channels[tier_keys[new_idx]])
        if isinstance(target_ch, discord.TextChannel) and isinstance(interaction.channel, discord.TextChannel):
            await interaction.channel.edit(category=target_ch.category)

        action = "Awans" if direction > 0 else "Degradacja"
        log_ch = guild.get_channel(cfg["media_changelog_channel_id"])
        if isinstance(log_ch, discord.TextChannel) and new_role:
            await log_ch.send(f"**{action}**: {member.mention} -> {new_role.mention} (przez {interaction.user.mention})")
        await interaction.response.send_message(f"Wykonano: {action} -> {new_role.mention if new_role else ''}")

    @discord.ui.button(label="Awans", style=discord.ButtonStyle.success)
    async def promote(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._shift_role(interaction, 1)

    @discord.ui.button(label="Degrad", style=discord.ButtonStyle.danger)
    async def demote(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self._shift_role(interaction, -1)


class MediaCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.bot.add_view(MediaApplyView())

    @commands.command(name="panel_media")
    @commands.has_permissions(administrator=True)
    async def media_panel(self, ctx: commands.Context) -> None:
        desc = (
            "Hej, tu możesz złożyć podanie! Wymagania:\n"
            "**@Twórca** — min. 2000 wyświetleń (TikTok/Shorts), min. 20 stałych widzów.\n"
            "**@Media** — min. 1000 wyświetleń (TikTok/Shorts), min. 15 stałych widzów.\n"
            "**@Mini Media** — min. 500 wyświetleń (TikTok/Shorts), min. 10 stałych widzów."
        )
        embed = discord.Embed(title="Rekrutacja Media", description=desc, color=discord.Color.purple())
        await ctx.send(embed=embed, view=MediaApplyView())

    @app_commands.command(name="changelog", description="Wpisz awans lub degradację w changelog mediów")
    @app_commands.describe(nick_osoby="Nick osoby", typ="awans lub degrad")
    @app_commands.choices(typ=[
        app_commands.Choice(name="awans", value="awans"),
        app_commands.Choice(name="degrad", value="degrad"),
    ])
    async def changelog(self, interaction: discord.Interaction, nick_osoby: str, typ: app_commands.Choice[str]) -> None:
        if not interaction.guild:
            return
        cfg = config.get_guild_cfg(interaction.guild.id)
        ch = interaction.guild.get_channel(cfg["media_changelog_channel_id"])
        if isinstance(ch, discord.TextChannel):
            await ch.send(f"**{typ.value.upper()}**: **{nick_osoby}** (przez {interaction.user.mention})")
        await interaction.response.send_message("Wysłano wpis na changelog.", ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(MediaCog(bot))
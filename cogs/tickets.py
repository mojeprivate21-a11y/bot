import asyncio
import discord
from discord.ext import commands
import aiosqlite
import config
import database


class TicketAnswersModal(discord.ui.Modal):
    def __init__(self, category_key: str) -> None:
        meta = config.TICKET_CATEGORIES[category_key]
        super().__init__(title=f"Ticket: {meta['label']}")
        self.category_key = category_key
        self.inputs: list[discord.ui.TextInput] = []
        for q in meta["questions"][:5]:
            field = discord.ui.TextInput(label=q, required=True, style=discord.TextStyle.paragraph)
            self.inputs.append(field)
            self.add_item(field)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if not guild or not isinstance(interaction.user, discord.Member):
            return
        cfg = config.get_guild_cfg(guild.id)
        meta = config.TICKET_CATEGORIES[self.category_key]
        category = guild.get_channel(meta["category_id"])
        support_role = guild.get_role(cfg["ticket_support_role_id"])

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True
            ),
        }
        if support_role:
            overwrites[support_role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True
            )

        channel = await guild.create_text_channel(
            name=f"ticket-{interaction.user.name}"[:90],
            category=category if isinstance(category, discord.CategoryChannel) else None,
            overwrites=overwrites,
        )

        lines = "\n".join(f"**{f.label}:** {f.value}" for f in self.inputs)
        embed = discord.Embed(
            title=f"Ticket — {meta['label']}", description=lines, color=discord.Color.blurple()
        )
        await channel.send(content=interaction.user.mention, embed=embed, view=TicketControlsView())

        async with aiosqlite.connect(database.DB_PATH) as db:
            await db.execute(
                "INSERT INTO tickets (guild_id, channel_id, owner_id, category_key, transcript) "
                "VALUES (?, ?, ?, ?, ?)",
                (guild.id, channel.id, interaction.user.id, self.category_key, f"{interaction.user}: {lines}\n"),
            )
            await db.commit()

        await interaction.response.send_message(f"Utworzono ticket: {channel.mention}", ephemeral=True)


class TicketCategorySelect(discord.ui.Select):
    def __init__(self) -> None:
        options = [
            discord.SelectOption(label=v["label"], value=k)
            for k, v in config.TICKET_CATEGORIES.items()
        ]
        super().__init__(placeholder="Wybierz kategorię ticketu...", options=options, custom_id="ticket_select")

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(TicketAnswersModal(self.values[0]))


class TicketPanelView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)
        self.add_item(TicketCategorySelect())


class TicketControlsView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label="Przejmij", style=discord.ButtonStyle.primary, custom_id="ticket_claim")
    async def claim(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        guild = interaction.guild
        if not guild or not isinstance(interaction.channel, discord.TextChannel):
            return
        async with aiosqlite.connect(database.DB_PATH) as db:
            cur = await db.execute(
                "SELECT claimed_by, owner_id FROM tickets WHERE guild_id = ? AND channel_id = ?",
                (guild.id, interaction.channel.id),
            )
            row = await cur.fetchone()
            if not row:
                return
            claimed_by, owner_id = row
            if claimed_by is not None:
                await interaction.response.send_message("Ten ticket został już przejęty.", ephemeral=True)
                return
            await db.execute(
                "UPDATE tickets SET claimed_by = ? WHERE guild_id = ? AND channel_id = ?",
                (interaction.user.id, guild.id, interaction.channel.id),
            )
            await db.commit()

        cfg = config.get_guild_cfg(guild.id)
        support_role = guild.get_role(cfg["ticket_support_role_id"])
        owner = guild.get_member(owner_id)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True
            ),
        }
        if owner:
            overwrites[owner] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True
            )
        if support_role:
            overwrites[support_role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=False, read_message_history=True
            )

        await interaction.channel.edit(overwrites=overwrites)
        await interaction.response.send_message(f"Ticket przejęty przez {interaction.user.mention}.")

    @discord.ui.button(label="Zamknij", style=discord.ButtonStyle.danger, custom_id="ticket_close")
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        guild = interaction.guild
        if not guild or not isinstance(interaction.channel, discord.TextChannel):
            return
        async with aiosqlite.connect(database.DB_PATH) as db:
            cur = await db.execute(
                "SELECT owner_id, claimed_by, messages_count, transcript "
                "FROM tickets WHERE guild_id = ? AND channel_id = ?",
                (guild.id, interaction.channel.id),
            )
            row = await cur.fetchone()
        if not row:
            return
        owner_id, claimed_by, msg_count, transcript = row

        member = interaction.user if isinstance(interaction.user, discord.Member) else None
        is_admin = bool(member and member.guild_permissions.administrator)
        if claimed_by not in (None, interaction.user.id) and not is_admin:
            await interaction.response.send_message("Zamknąć ticket może tylko osoba, która go przejęła.", ephemeral=True)
            return

        await database.add_admin_activity(
            guild.id,
            interaction.user.id,
            pct=config.TICKET_CLOSE_PERCENT,
            pts=config.TICKET_CLOSE_POINTS,
            ticket_inc=1,
        )

        cfg = config.get_guild_cfg(guild.id)
        log_ch = guild.get_channel(cfg["ticket_logs_channel_id"])
        if isinstance(log_ch, discord.TextChannel):
            embed = discord.Embed(title="Zamknięto ticket", color=discord.Color.orange())
            embed.add_field(name="Serwer", value=guild.name)
            embed.add_field(name="Kanał", value=interaction.channel.name)
            embed.add_field(name="Autor", value=f"<@{owner_id}>")
            embed.add_field(name="Przejął", value=f"<@{claimed_by}>" if claimed_by else "Brak")
            embed.add_field(name="Zamknął", value=interaction.user.mention)
            embed.add_field(name="Liczba wiadomości", value=str(msg_count))
            embed.description = f"```text\n{transcript[-1500:]}\n```"
            await log_ch.send(embed=embed)

        await interaction.response.send_message("Ticket zostanie zamknięty za 5 sekund...")
        await asyncio.sleep(5)
        async with aiosqlite.connect(database.DB_PATH) as db:
            await db.execute(
                "DELETE FROM tickets WHERE guild_id = ? AND channel_id = ?",
                (guild.id, interaction.channel.id),
            )
            await db.commit()
        await interaction.channel.delete(reason=f"Zamknięty przez {interaction.user}")


class TicketsCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.bot.add_view(TicketPanelView())
        self.bot.add_view(TicketControlsView())

    @commands.command(name="panel_ticketow")
    @commands.has_permissions(administrator=True)
    async def ticket_panel(self, ctx: commands.Context) -> None:
        embed = discord.Embed(
            title="Centrum Pomocy", description="Wybierz kategorię z listy poniżej.", color=discord.Color.blurple()
        )
        await ctx.send(embed=embed, view=TicketPanelView())

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return
        async with aiosqlite.connect(database.DB_PATH) as db:
            cur = await db.execute(
                "SELECT 1 FROM tickets WHERE guild_id = ? AND channel_id = ?",
                (message.guild.id, message.channel.id),
            )
            if not await cur.fetchone():
                return
            line = f"{message.author}: {message.content}\n"
            await db.execute(
                "UPDATE tickets SET messages_count = messages_count + 1, transcript = transcript || ? "
                "WHERE guild_id = ? AND channel_id = ?",
                (line, message.guild.id, message.channel.id),
            )
            await db.commit()
        await database.add_admin_activity(
            message.guild.id,
            message.author.id,
            pct=config.MSG_PERCENT,
            pts=config.MSG_POINTS,
            msg_inc=1,
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(TicketsCog(bot))
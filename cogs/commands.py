"""Slash commands."""

import discord
from discord.ext import commands

from core.util import is_owner

OWNER_ONLY = "Only Lykus can do that."


class Commands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # ---------- everyone ----------

    @discord.slash_command(name="ping", description="Check if GUI is online")
    async def ping(self, ctx: discord.ApplicationContext):
        await ctx.respond(f"pong. {round(self.bot.latency * 1000)}ms")

    @discord.slash_command(name="memories", description="See what GUI remembers about you")
    async def memories(self, ctx: discord.ApplicationContext):
        rows = self.bot.memory.all(str(ctx.author.id))
        if not rows:
            await ctx.respond("I don't remember anything about you yet.", ephemeral=True)
            return
        text = "\n".join(f"{i}. {r['content']} ({r['importance']}/10)" for i, r in enumerate(rows, 1))
        await ctx.respond(text[:1900], ephemeral=True)

    @discord.slash_command(name="forget", description="Wipe everything GUI remembers about you")
    async def forget(self, ctx: discord.ApplicationContext):
        n = self.bot.memory.clear(str(ctx.author.id))
        self.bot.history.clear(ctx.channel_id)
        await ctx.respond(f"wiped {n} memories. who are you again?", ephemeral=True)

    @discord.slash_command(name="optout", description="Stop GUI from randomly DMing you")
    async def optout(self, ctx: discord.ApplicationContext):
        ok = self.bot.dm_targets.set_random(ctx.author.id, False)
        await ctx.respond("fine, I'll stop randomly messaging you." if ok
                          else "I wasn't going to randomly DM you anyway.", ephemeral=True)

    @discord.slash_command(name="optin", description="Allow GUI to randomly DM you again")
    async def optin(self, ctx: discord.ApplicationContext):
        ok = self.bot.dm_targets.set_random(ctx.author.id, True)
        await ctx.respond("okay, no promises on when." if ok
                          else "You're not on my DM list. Ask Lykus.", ephemeral=True)

    # ---------- owner: DM targets ----------

    dm = discord.SlashCommandGroup("dm", "Owner: manage who GUI can DM")

    @dm.command(name="add", description="Allow a user to DM GUI and receive random DMs")
    async def dm_add(
        self, ctx: discord.ApplicationContext,
        user: discord.Option(discord.User, "Who to add"),
        random_dms: discord.Option(bool, "Include in random DMs", default=True),
    ):
        if not is_owner(ctx.author.id):
            return await ctx.respond(OWNER_ONLY, ephemeral=True)
        self.bot.dm_targets.add(user.id, str(user), random_dms)
        await ctx.respond(f"Added {user}. Random DMs: {'on' if random_dms else 'off'}.", ephemeral=True)

    @dm.command(name="remove", description="Remove a user from the DM list")
    async def dm_remove(
        self, ctx: discord.ApplicationContext,
        user: discord.Option(discord.User, "Who to remove"),
    ):
        if not is_owner(ctx.author.id):
            return await ctx.respond(OWNER_ONLY, ephemeral=True)
        ok = self.bot.dm_targets.remove(user.id)
        await ctx.respond(f"Removed {user}." if ok else f"{user} wasn't on the list.", ephemeral=True)

    @dm.command(name="list", description="Show the DM list")
    async def dm_list(self, ctx: discord.ApplicationContext):
        if not is_owner(ctx.author.id):
            return await ctx.respond(OWNER_ONLY, ephemeral=True)
        rows = self.bot.dm_targets.all()
        if not rows:
            return await ctx.respond("Nobody on the list.", ephemeral=True)
        text = "\n".join(
            f"{r['username']} (`{r['user_id']}`) random DMs: {'on' if r['random_dm'] else 'off'}"
            for r in rows
        )
        await ctx.respond(text[:1900], ephemeral=True)

    @dm.command(name="now", description="Make GUI DM someone right now (for testing)")
    async def dm_now(
        self, ctx: discord.ApplicationContext,
        user: discord.Option(discord.User, "Who to DM"),
    ):
        if not is_owner(ctx.author.id):
            return await ctx.respond(OWNER_ONLY, ephemeral=True)
        if not self.bot.dm_targets.is_target(user.id):
            return await ctx.respond("Add them with /dm add first.", ephemeral=True)
        await ctx.defer(ephemeral=True)
        cog = self.bot.get_cog("RandomDM")
        ok, info = await cog.send_random_dm(user.id)
        await ctx.followup.send(("Sent: " if ok else "Failed: ") + info[:1500], ephemeral=True)


def setup(bot):
    bot.add_cog(Commands(bot))

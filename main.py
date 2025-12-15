import os
import asyncio
from dotenv import load_dotenv

import discord
from discord.ext import commands
from pystyle import Colors, Colorate
from keep_alive import keep_alive

# --- Load env ---
load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
if not DISCORD_TOKEN:
    raise SystemExit("❌ DISCORD_TOKEN introuvable dans .env")

admin_user_id_env = os.getenv("admin_user_id")
if not admin_user_id_env:
    raise SystemExit("❌ admin_user_id introuvable dans .env")
try:
    ADMIN_USER_ID = int(admin_user_id_env)
except ValueError:
    raise SystemExit("❌ admin_user_id doit être un entier (ID Discord).")

WHITELIST_FILE = os.getenv("WHITELIST_FILE", "wl.txt")  # Option A par défaut

# Création du fichier de whitelist s'il n'existe pas
if not os.path.exists(WHITELIST_FILE):
    with open(WHITELIST_FILE, "w", encoding="utf-8") as f:
        f.write("")  # fichier vide créé

# --- Bot setup ---
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)


# --- Utilitaires ---
def get_avatar_url(user: discord.abc.User) -> str:
    """Retourne une URL d'avatar, compatible Member/User et cas d'absence d'avatar."""
    try:
        # discord.py 2.x : .avatar peut être None or Asset
        avatar = getattr(user, "avatar", None)
        if avatar:
            return avatar.url
    except Exception:
        pass

    try:
        return user.display_avatar.url
    except Exception:
        return ""


def read_whitelist() -> list:
    with open(WHITELIST_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def write_whitelist(lines: list):
    with open(WHITELIST_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def is_whitelisted(user_id: int) -> bool:
    return str(user_id) in read_whitelist()


def make_not_authorized_embed(ctx, title="WL Manager"):
    embed = discord.Embed(
        title=title,
        description="`❌` **You are not authorized to use this command.**\nOnly the `bot owner` can use this command.",
        color=discord.Color(0x17004e),
    )
    avatar_url = get_avatar_url(ctx.author)
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    embed.set_footer(text=f"Requested by {ctx.author}", icon_url=avatar_url if avatar_url else None)
    return embed


def make_basic_embed(title: str, description: str) -> discord.Embed:
    return discord.Embed(title=title, description=description, color=discord.Color(0x17004e))


# --- Events ---
@bot.event
async def on_ready():
    print(
        Colorate.Horizontal(
            Colors.purple_to_blue,
            """
 ██████╗ ███╗   ███╗ █████╗ ██╗     ██╗         ██████╗  ██████╗ ████████╗
 ██╔══██╗████╗ ████║██╔══██╗██║     ██║         ██╔══██╗██╔═══██╗╚══██╔══╝
 ██║  ██║██╔████╔██║███████║██║     ██║         ██████╔╝██║   ██║   ██║   
 ██║  ██║██║╚██╔╝██║██╔══██║██║     ██║         ██╔══██╗██║   ██║   ██║   
 ██████╔╝██║ ╚═╝ ██║██║  ██║███████╗███████╗    ██████╔╝╚██████╔╝   ██║   
 ╚═════╝ ╚═╝     ╚═╝╚═╝  ╚═╝╚══════╝╚══════╝    ╚═════╝  ╚═════╝    ╚═╝   
"""
        )
    )
    print(Colorate.Horizontal(Colors.purple_to_blue, f"[+] Connected as {bot.user.name} ({bot.user.id})"))


# --- Commands helpers / checks ---
def admin_check(ctx) -> bool:
    return ctx.author.id == ADMIN_USER_ID


async def require_admin(ctx) -> bool:
    if not admin_check(ctx):
        await ctx.send(embed=make_not_authorized_embed(ctx, title="WL Manager"))
        return False
    return True


async def require_whitelisted(ctx) -> bool:
    if not is_whitelisted(ctx.author.id):
        embed = discord.Embed(
            title="Commands Panel",
            description="`❌` **You are not authorized to use this command.**\nContact a staff member to be `whitelist`.",
            color=discord.Color(0x17004e),
        )
        avatar_url = get_avatar_url(ctx.author)
        if avatar_url:
            embed.set_thumbnail(url=avatar_url)
            embed.set_footer(text=f"Requested by {ctx.author}", icon_url=avatar_url)
        else:
            embed.set_footer(text=f"Requested by {ctx.author}")
        await ctx.send(embed=embed)
        return False
    return True


# --- Commands ---
@bot.command(name="wl")
async def whitelist(ctx, user_id: int):
    if not await require_admin(ctx):
        return

    whitelist = read_whitelist()
    if str(user_id) in whitelist:
        embed = make_basic_embed("WL Manager", f"`✅` **User with ID `{user_id}` is already in the bot whitelist.**")
    else:
        whitelist.append(str(user_id))
        write_whitelist(whitelist)
        embed = make_basic_embed("WL Manager", f"`✅` **User with ID `{user_id}` has been successfuly added to the bot whitelist.**")
    avatar_url = get_avatar_url(ctx.author)
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    embed.set_footer(text=f"Requested by {ctx.author}")
    await ctx.send(embed=embed)


@bot.command(name="unwl")
async def unwhitelist(ctx, user_id: int):
    if not await require_admin(ctx):
        return

    whitelist = read_whitelist()
    if str(user_id) not in whitelist:
        embed = make_basic_embed("WL Manager", f"`❌` **User with ID `{user_id}` is not in the bot whitelist.**")
        avatar_url = get_avatar_url(ctx.author)
        if avatar_url:
            embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text=f"Requested by {ctx.author}")
        await ctx.send(embed=embed)
        return

    whitelist.remove(str(user_id))
    write_whitelist(whitelist)
    embed = make_basic_embed("WL Manager", f"`✅` **User with ID `{user_id}` has been removed from the bot whitelist.**")
    avatar_url = get_avatar_url(ctx.author)
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    embed.set_footer(text=f"Requested by {ctx.author}")
    await ctx.send(embed=embed)


@bot.command(name="cmd")
async def command_panel(ctx):
    if not await require_whitelisted(ctx):
        return

    description = (
        "1. `ping` → **Displays bot latency.**\n"
        "2. `dm <user_id> <message>` → **Send a private message to a member with the bot.**\n"
        "3. `dmall <0/1/2/3> <all/on/off> <message>` → **Send a message to everyone on the server.**\n"
        "4. `servers` → **Show the servers where the bot is.**\n"
        "5. `get <server_id>` → **Get an invitation to a server where the bot is.**\n"
        "6. `wl <user_id>` → **Whitelist an user.**\n"
        "7. `unwl <user_id>` → **UnWhitelist an user.**"
    )
    embed = make_basic_embed("Commands Panel", description)
    avatar_url = get_avatar_url(ctx.author)
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    embed.set_footer(text=f"Requested by {ctx.author}")
    await ctx.send(embed=embed)


@bot.command(name="ping")
async def ping(ctx):
    if not await require_whitelisted(ctx):
        return
    latency = round(bot.latency * 1000)
    embed = make_basic_embed("Bot Latency", f"`🤖` The bot's latency is\n`{latency}ms`.")
    avatar_url = get_avatar_url(ctx.author)
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    embed.set_footer(text=f"Requested by {ctx.author}")
    await ctx.send(embed=embed)


@bot.command(name="dm")
async def send_dm(ctx, user_id: int, *, message: str):
    if not await require_whitelisted(ctx):
        return
    try:
        user = await bot.fetch_user(user_id)
        if user:
            await user.send(message)
            embed = make_basic_embed("DM Command", f"`✅` Message sent successfully to `{user}`!\n**Message** : *{message}*")
            avatar_url = get_avatar_url(ctx.author)
            if avatar_url:
                embed.set_thumbnail(url=avatar_url)
            embed.set_footer(text=f"Requested by {ctx.author}")
            await ctx.send(embed=embed)
            print(Colorate.Horizontal(Colors.purple_to_blue, f"[+] Message sent to {user} | '{message}'"))
        else:
            embed = make_basic_embed("DM Command", "`❌` **Invalid user id...**\nTry another id.")
            avatar_url = get_avatar_url(ctx.author)
            if avatar_url:
                embed.set_thumbnail(url=avatar_url)
            embed.set_footer(text=f"Requested by {ctx.author}")
            await ctx.send(embed=embed)
    except discord.Forbidden:
        embed = make_basic_embed("DM Command", "`❌` **Permission denied...**\nMake sure the bot can DM this user.")
        avatar_url = get_avatar_url(ctx.author)
        if avatar_url:
            embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text=f"Requested by {ctx.author}")
        await ctx.send(embed=embed)
    except Exception as e:
        embed = make_basic_embed("DM Command", f"`❌` **Erreur :** `{e}`")
        await ctx.send(embed=embed)


@bot.command(name="dmall")
async def send_dm_all(ctx, cooldown: int, target: str, *, message_content: str):
    """
    cooldown: int between 0 and 3 (seconds) - respect Discord rate limits!
    target: 'all', 'on', or 'off'
    """
    if not await require_whitelisted(ctx):
        return

    if cooldown < 0 or cooldown > 3:
        embed = make_basic_embed("DMall Command", "`❌` **The cooldown must be between `0` and `3`.**\nCheck the `cmd` commande for help.")
        await ctx.send(embed=embed)
        return

    valid_targets = ["all", "off", "on"]
    if target not in valid_targets:
        embed = make_basic_embed("DMall Command", "`❌` **The target must be `all`, `off` or `on`.**\nCheck the `cmd` commande for help.")
        await ctx.send(embed=embed)
        return

    success_count = 0
    failure_count = 0

    if target == "all":
        members = ctx.guild.members
    elif target == "off":
        members = [m for m in ctx.guild.members if m.status == discord.Status.offline and not m.bot]
    else:  # on
        members = [m for m in ctx.guild.members if m.status in (discord.Status.online, discord.Status.dnd, discord.Status.idle) and not m.bot]

    for member in members:
        try:
            if not member.bot:
                await member.send(message_content)
                print(Colorate.Horizontal(Colors.purple_to_blue, f"[+] Message sent to {member} | '{message_content}'"))
                success_count += 1
                await asyncio.sleep(cooldown)
        except discord.Forbidden:
            print(Colorate.Horizontal(Colors.purple_to_blue, f"[-] Unable to send a message to {member}"))
            failure_count += 1
        except Exception as e:
            print(Colorate.Horizontal(Colors.purple_to_blue, f"[-] Error sending to {member}: {e}"))
            failure_count += 1

    embed = make_basic_embed("DMall Command", f"`✅` **DMall finished !**\nI successfuly sended a message to `{success_count} users`.\nI got `{failure_count} failure`.")
    avatar_url = get_avatar_url(ctx.author)
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    embed.set_footer(text=f"Requested by {ctx.author}")
    await ctx.send(embed=embed)
    print(Colorate.Horizontal(Colors.purple_to_blue, f"[+] Successfuly sended {success_count} messages !"))
    print(Colorate.Horizontal(Colors.purple_to_blue, f"[-] Got {failure_count} failure"))


@bot.command(name="servers")
async def show_servers(ctx):
    if not await require_whitelisted(ctx):
        return

    guilds_info = []
    for guild in bot.guilds:
        members_count = len(guild.members)
        guilds_info.append({"name": guild.name, "id": guild.id, "members_count": members_count})

    guilds_info.sort(key=lambda x: x["members_count"], reverse=True)

    embed = make_basic_embed("Servers List", "Here is the list of servers where I am present:")
    for info in guilds_info:
        embed.add_field(name=f"- {info['name']} (ID: {info['id']})", value=f" - Members: {info['members_count']}", inline=False)

    avatar_url = get_avatar_url(ctx.author)
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    embed.set_footer(text=f"Requested by {ctx.author}")
    await ctx.send(embed=embed)


@bot.command(name="get")
async def get_server_invite(ctx, server_id: int):
    if not await require_whitelisted(ctx):
        return

    server = bot.get_guild(server_id)
    if server is None:
        embed = make_basic_embed("Server Invite Manager", f"`❌` **Server with ID `{server_id}` not found.**")
        avatar_url = get_avatar_url(ctx.author)
        if avatar_url:
            embed.set_thumbnail(url=avatar_url)
        embed.set_footer(text=f"Requested by {ctx.author}")
        await ctx.send(embed=embed)
        return

    # Try to find a text channel where the bot can create an invite
    invite = None
    for channel in server.text_channels:
        try:
            if channel.permissions_for(server.me).create_instant_invite:
                invite = await channel.create_invite(max_uses=1, unique=True)
                break
        except Exception:
            continue

    if invite is None:
        embed = make_basic_embed("Server Invite Manager", "`❌` **Unable to create an invite (no suitable channel / permissions).**")
    else:
        embed = make_basic_embed("Server Invite Manager", f"`✅` **Here is the invitation to the server with ID `{server_id}`:**\n{invite.url}")

    avatar_url = get_avatar_url(ctx.author)
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)
    embed.set_footer(text=f"Requested by {ctx.author}")
    await ctx.send(embed=embed)


# --- Run bot ---
keep_alive()
bot.run(DISCORD_TOKEN)


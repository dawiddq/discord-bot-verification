import discord
from discord import app_commands
from discord.ext import commands
import os

# ------------------- KONFIG -------------------
intents = discord.Intents.default()
intents.members = True
intents.messages = True

bot = commands.Bot(command_prefix="/", intents=intents)
tree = bot.tree

# Słownik do warnów
warns = {}

# Lista autoryzowanych użytkowników (po weryfikacji)
authorized_users = set()

# ID kanału weryfikacji (ustaw swój)
VERIFICATION_CHANNEL_ID = 123456789012345678

# ------------------- DEKORATOR DLA AUTORYZACJI -------------------
def only_authorized():
    async def predicate(interaction: discord.Interaction):
        if interaction.user.id not in authorized_users:
            await interaction.response.send_message(
                "❌ Nie jesteś autoryzowany do używania tej komendy.", ephemeral=True
            )
            return False
        return True
    return app_commands.check(predicate)

# ------------------- EVENT READY -------------------
@bot.event
async def on_ready():
    print(f"✅ Zalogowano jako {bot.user}")
    try:
        synced = await tree.sync()
        print(f"Synced {len(synced)} komend slash")
    except Exception as e:
        print(e)

# ------------------- WERYFIKACJA -------------------
@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if message.channel.id == VERIFICATION_CHANNEL_ID:
        await message.channel.send(
            f"Użytkownik {message.author.mention} wysłał wiadomość – oczekuje na autoryzację."
        )
    
    await bot.process_commands(message)

# ------------------- SLASH COMMANDS -------------------

# BAN
@tree.command(name="ban", description="Zbanuj użytkownika")
@app_commands.default_permissions(ban_members=True)
@only_authorized()
async def ban(interaction: discord.Interaction, member: discord.Member, reason: str = "Brak powodu"):
    await member.ban(reason=reason)
    await interaction.response.send_message(f"⛔ {member} został zbanowany! Powód: {reason}")

# WARN
@tree.command(name="warn", description="Dodaj warn użytkownikowi")
@app_commands.default_permissions(kick_members=True)
@only_authorized()
async def warn(interaction: discord.Interaction, member: discord.Member, reason: str = "Brak powodu"):
    if member.id not in warns:
        warns[member.id] = 0
    warns[member.id] += 1
    await interaction.response.send_message(f"⚠️ {member} otrzymał warn ({warns[member.id]}). Powód: {reason}")

# MUTE
@tree.command(name="mute", description="Wycisz użytkownika")
@app_commands.default_permissions(manage_roles=True)
@only_authorized()
async def mute(interaction: discord.Interaction, member: discord.Member):
    role = discord.utils.get(interaction.guild.roles, name="Muted")
    if not role:
        role = await interaction.guild.create_role(name="Muted")
        for channel in interaction.guild.channels:
            await channel.set_permissions(role, send_messages=False)
    await member.add_roles(role)
    await interaction.response.send_message(f"🔇 {member} został wyciszony!")

# OGŁOSZENIE
@tree.command(name="ogloszenie", description="Wyślij ogłoszenie")
@app_commands.default_permissions(administrator=True)
@only_authorized()
async def ogloszenie(interaction: discord.Interaction, tresc: str):
    embed = discord.Embed(title="📢 Ogłoszenie", description=tresc, color=discord.Color.blue())
    await interaction.response.send_message(embed=embed)

# ADD – dodaje użytkownika do autoryzowanych
@tree.command(name="add", description="Dodaj użytkownika do autoryzowanych")
@app_commands.default_permissions(administrator=True)
async def add(interaction: discord.Interaction, member: discord.Member):
    authorized_users.add(member.id)
    await interaction.response.send_message(f"✅ {member} został dodany do autoryzowanych.")

# ------------------- START -------------------
TOKEN = os.getenv("DISCORD_TOKEN")
bot.run(TOKEN)

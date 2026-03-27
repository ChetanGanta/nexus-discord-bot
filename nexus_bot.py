import discord
from discord.ext import commands
from discord import app_commands
import sqlite3
import re
import logging

# --- 1. CONFIGURATION ---
TOKEN = "YOUR_BOT_TOKEN_HERE"
LOG_CHANNEL_ID = 1234567890  # Replace with your Audit Log Channel ID

# --- 2. LOGGING SETUP ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[logging.FileHandler("nexus.log"), logging.StreamHandler()]
)
logger = logging.getLogger('NEXUS')

# --- 3. DATABASE & CUSTOM PREFIX SETUP ---
# Initialize DB tables for custom prefixes and tickets
conn = sqlite3.connect('nexus.db')
conn.execute('CREATE TABLE IF NOT EXISTS guilds (guild_id TEXT PRIMARY KEY, prefix TEXT)')
conn.execute('CREATE TABLE IF NOT EXISTS tickets (user_id TEXT, channel_id TEXT)')
conn.commit()

def get_prefix(bot, message):
    """Fetches the custom prefix for a server, defaults to '!'"""
    if not message.guild:
        return '!'
    cursor = conn.cursor()
    cursor.execute('SELECT prefix FROM guilds WHERE guild_id = ?', (str(message.guild.id),))
    result = cursor.fetchone()
    return result[0] if result else '!'

# --- 4. TICKET SYSTEM UI ---
class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None) # Persistent across restarts

    @discord.ui.button(label="📩 Open Ticket", style=discord.ButtonStyle.primary, custom_id="nexus:open_ticket")
    async def create_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        
        # Permissions: Only the user and the bot can see this channel
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, manage_channels=True)
        }
        
        channel = await guild.create_text_channel(f"ticket-{user.name}", overwrites=overwrites)
        await interaction.response.send_message(f"✅ Ticket created: {channel.mention}", ephemeral=True)
        await channel.send(f"Welcome {user.mention}. Please describe your issue. Support staff will arrive shortly.")

# --- 5. MAIN BOT CLASS ---
class Nexus(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix=get_prefix, intents=intents)

    async def setup_hook(self):
        self.add_view(TicketView()) # Register ticket buttons
        await self.tree.sync()      # Sync Slash Commands with Discord
        logger.info("Bot setup complete. Commands synced.")

    async def on_ready(self):
        logger.info(f'NEXUS is online and logged in as {self.user}')

bot = Nexus()

# --- 6. EVENTS (AUTO-MOD, WELCOME, AUDIT LOG) ---
@bot.event
async def on_message(message):
    if message.author.bot: 
        return
    
    # [FEATURE: Auto-Moderation with Regex]
    # Detects common scam links and Discord invites
    scam_pattern = r"(discord\.gg\/|bit\.ly\/|free-nitro|steam-free)"
    if re.search(scam_pattern, message.content, re.IGNORECASE):
        await message.delete()
        await message.channel.send(f"⚠️ {message.author.mention}, unauthorized links are prohibited by auto-mod.", delete_after=5)
        
        # [FEATURE: Audit Logging]
        log_channel = bot.get_channel(LOG_CHANNEL_ID)
        if log_channel:
            await log_channel.send(f"🛡️ **Auto-Mod**: Deleted a flagged message from {message.author.mention} in {message.channel.mention}.")
        return # Stop processing so commands don't trigger from deleted messages

    await bot.process_commands(message)

@bot.event
async def on_member_join(member):
    # [FEATURE: Welcome Messages]
    if member.guild.system_channel:
        await member.guild.system_channel.send(f"Welcome to the server, {member.mention}! Please read the rules.")
    
    # [FEATURE: Audit Logging]
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    if log_channel:
        await log_channel.send(f"📥 **Audit Log**: {member.name} (`{member.id}`) joined the server.")

# --- 7. SLASH COMMANDS ---

# [FEATURE: Role Management]
@bot.tree.command(name="role", description="Add or remove a role from a user")
@app_commands.checks.has_permissions(manage_roles=True)
async def manage_role(interaction: discord.Interaction, action: str, member: discord.Member, role: discord.Role):
    """Action should be 'add' or 'remove'"""
    if action.lower() == 'add':
        await member.add_roles(role)
        await interaction.response.send_message(f"✅ Added {role.name} to {member.display_name}.", ephemeral=True)
    elif action.lower() == 'remove':
        await member.remove_roles(role)
        await interaction.response.send_message(f"✅ Removed {role.name} from {member.display_name}.", ephemeral=True)
    else:
        await interaction.response.send_message("❌ Invalid action. Use 'add' or 'remove'.", ephemeral=True)

# [FEATURE: Custom Prefix Support]
@bot.tree.command(name="set_prefix", description="Change the bot's text command prefix for this server")
@app_commands.checks.has_permissions(administrator=True)
async def set_prefix(interaction: discord.Interaction, new_prefix: str):
    cursor = conn.cursor()
    cursor.execute('INSERT OR REPLACE INTO guilds (guild_id, prefix) VALUES (?, ?)', (str(interaction.guild_id), new_prefix))
    conn.commit()
    await interaction.response.send_message(f"✅ Prefix updated to `{new_prefix}`", ephemeral=True)

# [FEATURE: Rate Limiting]
@bot.tree.command(name="report", description="Report an issue (Rate limited to 1 per minute)")
@app_commands.checks.cooldown(1, 60.0, key=lambda i: (i.guild_id, i.user.id)) # 1 use per 60 seconds per user
async def report(interaction: discord.Interaction, issue: str):
    log_channel = bot.get_channel(LOG_CHANNEL_ID)
    if log_channel:
        await log_channel.send(f"🚨 **User Report** from {interaction.user.mention}: {issue}")
    await interaction.response.send_message("Your report has been submitted to the admins.", ephemeral=True)

# Handle Rate Limit Errors Gracefully
@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.CommandOnCooldown):
        await interaction.response.send_message(f"⏳ Whoa there! Please try again in {round(error.retry_after, 1)} seconds.", ephemeral=True)
    elif isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("❌ You do not have permission to use this command.", ephemeral=True)
    else:
        logger.error(f"Command error: {error}")

# [FEATURE: Ticket System Setup]
@bot.tree.command(name="setup_tickets", description="Spawn the support ticket button here")
@app_commands.checks.has_permissions(administrator=True)
async def setup_tickets(interaction: discord.Interaction):
    embed = discord.Embed(title="Server Support", description="Click the button below to open a private ticket with our staff team.", color=discord.Color.blue())
    await interaction.channel.send(embed=embed, view=TicketView())
    await interaction.response.send_message("✅ Ticket panel deployed.", ephemeral=True)

# Run the bot
if __name__ == '__main__':
    bot.run(TOKEN)
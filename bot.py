import discord
from discord.ext import commands, tasks
from typing import Literal
import asyncio
import os
import json
import random
import aiohttp
from datetime import datetime
from utils.data_manager import DataManager
from utils.price_engine import PriceEngine
from utils.events import GlobalEventManager
from utils.seasonal import SeasonalManager
from api.server import start_api_server_thread

# Bot setup with required intents
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix='sim ', intents=intents, help_command=None)

# Initialize core systems
data_manager = DataManager()
price_engine = PriceEngine(data_manager)
event_manager = None
seasonal_manager = SeasonalManager()

# Status webhook for notifications (placeholder URL - should be replaced with actual webhook)
STATUS_WEBHOOK_URL = os.getenv("STATUS_WEBHOOK_URL", "https://discord.com/api/webhooks/example/placeholder")

# Emergency shutdown system
EMERGENCY_CHANNEL_ID = 1396463910579605605
RATE_LIMIT_THRESHOLD = 100  # Commands per minute before emergency shutdown
command_count_per_minute = 0
last_reset_time = datetime.now()

async def send_status_webhook(title, description, color):
    """Send status notifications via webhook"""
    try:
        async with aiohttp.ClientSession() as session:
            webhook_data = {
                "embeds": [{
                    "title": title,
                    "description": description,
                    "color": color,
                    "timestamp": datetime.utcnow().isoformat(),
                    "footer": {
                        "text": "SimCoin Bot Status"
                    }
                }]
            }
            async with session.post(STATUS_WEBHOOK_URL, json=webhook_data) as resp:
                if resp.status == 204:
                    print(f"Status webhook sent: {title}")
                else:
                    print(f"Failed to send status webhook: {resp.status}")
    except Exception as e:
        print(f"Error sending status webhook: {e}")

async def emergency_shutdown():
    """Emergency shutdown when rate limit is exceeded"""
    try:
        channel = bot.get_channel(EMERGENCY_CHANNEL_ID)
        if channel and hasattr(channel, 'send'):
            embed = discord.Embed(
                title="🚨 Emergency Shutdown",
                description="<@&testrole>\n\nHey! Simcoin is feeling little bit unwell! He will be going offline for a powernap of around 1 hour! He will be back soon!",
                color=0xff0000
            )
            embed.set_footer(text="Bot will restart automatically in 1 hour")
            await channel.send(embed=embed)
        
        print("🚨 EMERGENCY SHUTDOWN: Rate limit exceeded!")
        await send_status_webhook("🚨 Emergency Shutdown", "Rate limit exceeded - Bot going offline", 0xff0000)
        
        # Wait 1 hour before allowing restart
        await asyncio.sleep(3600)
        
    except Exception as e:
        print(f"Error during emergency shutdown: {e}")
    finally:
        await bot.close()

async def check_rate_limit():
    """Check if rate limit is exceeded"""
    global command_count_per_minute, last_reset_time
    
    current_time = datetime.now()
    if (current_time - last_reset_time).seconds >= 60:
        command_count_per_minute = 0
        last_reset_time = current_time
    
    command_count_per_minute += 1
    
    if command_count_per_minute > RATE_LIMIT_THRESHOLD:
        await emergency_shutdown()

@bot.event 
async def on_interaction(interaction):
    """Handle interactions and rate limiting"""
    try:
        await check_rate_limit()
    except Exception as e:
        print(f"Rate limiting error: {e}")

@bot.event
async def on_ready():
    """Bot startup event handler"""
    global event_manager
    
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is in {len(bot.guilds)} guilds')
    
    # Initialize event manager
    event_manager = GlobalEventManager(bot)
    bot.event_manager = event_manager
    
    # Start API server
    api_thread = start_api_server_thread(host='0.0.0.0', port=5000)
    print(f'🌐 API Server started in thread: {api_thread.name}')
    
    # Generate invite URL
    if bot.user:
        bot_id = bot.user.id
        invite_url = f'https://discord.com/api/oauth2/authorize?client_id={bot_id}&permissions=2147483648&scope=bot%20applications.commands'
    else:
        invite_url = "Bot user not available"
    
    print(f'\n🤖 Bot Invite URL:')
    print(f'{invite_url}')
    print(f'\nAdd this bot to your server to start using SimCoin!')
    print(f'Use /start to begin your SimCoin journey once added to a server.\n')
    print(f'📡 REST API Available at: http://localhost:5000')
    print(f'📚 API Documentation: http://localhost:5000/')
    print(f'🔑 Generate API keys via: POST /api/v1/auth/generate-key (admin required)\n')
    
    # Start background tasks
    update_prices.start()
    update_bot_status.start()
    check_global_events.start()
    
    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash commands:")
        for command in synced:
            print(f"  - /{command.name}: {command.description}")
    except Exception as e:
        print(f"Failed to sync commands: {e}")
    
    # Send status webhook
    await send_status_webhook(
        "🟢 SimCoin Bot Online",
        f"SimCoin bot has successfully connected and is now online!\n\n**Guilds:** {len(bot.guilds)}\n**Status:** Fully operational\n**Features:** All systems active",
        0x00ff00
    )

@tasks.loop(seconds=3600)  # Base interval, will be randomized
async def update_prices():
    """Update cryptocurrency prices with random intervals"""
    try:
        market_cog = bot.get_cog('Market')
        if market_cog and hasattr(market_cog, 'price_engine'):
            try:
                await market_cog.price_engine.update_all_prices()
                print("Updated cryptocurrency prices")
            except Exception as e:
                print(f"Error updating prices: {e}")
        
        await announce_price_changes()
        
        # Randomize next interval (2-3 hours)
        if hasattr(update_prices, 'change_interval'):
            update_prices.change_interval(seconds=random.randint(7200, 10800))
        
    except Exception as e:
        print(f"Error updating prices: {e}")
        if hasattr(update_prices, 'change_interval'):
            update_prices.change_interval(seconds=3600)

@tasks.loop(minutes=5)
async def update_bot_status():
    """Update bot activity status"""
    try:
        current_time = datetime.now()
        if (current_time.minute // 5) % 2 == 0:
            await bot.change_presence(activity=discord.Game(name="/start"))
        else:
            await bot.change_presence(activity=discord.Game(name="/help"))
    except Exception as e:
        print(f"Error updating bot status: {e}")

@tasks.loop(minutes=30)
async def check_global_events():
    """Check for global events and seasonal changes"""
    try:
        global event_manager
        if event_manager:
            event_manager.check_random_events()
            event_manager.cleanup_expired_events()
            seasonal_manager.check_season_change()
            print("Checked global events and seasonal changes")
    except Exception as e:
        print(f"Error checking global events: {e}")

@update_prices.before_loop
async def before_update_prices():
    await bot.wait_until_ready()

@update_bot_status.before_loop
async def before_update_status():
    await bot.wait_until_ready()

@check_global_events.before_loop
async def before_check_events():
    await bot.wait_until_ready()

async def announce_price_changes():
    """Announce significant price changes to announcement channel"""
    try:
        # Use environment variable for announcement channel ID
        announcement_channel_id = os.getenv("ANNOUNCEMENT_CHANNEL_ID")
        if not announcement_channel_id:
            return
            
        try:
            announcement_channel = bot.get_channel(int(announcement_channel_id))
            if not announcement_channel or not hasattr(announcement_channel, 'send'):
                return
        except (ValueError, TypeError):
            return
        
        prices = data_manager.load_prices()
        significant_changes = []
        
        for coin_name, coin_data in prices.items():
            price_change = coin_data.get('price_change', 0)
            if abs(price_change) >= 10:
                emoji = "🚀" if price_change > 0 else "📉"
                significant_changes.append(f"{emoji} **{coin_name}**: {price_change:+.1f}%")
        
        if significant_changes:
            embed = discord.Embed(
                title="📊 Significant Market Movement!",
                description="\n".join(significant_changes),
                color=0x00ff00 if any(prices[coin].get('price_change', 0) > 0 for coin in prices) else 0xff0000
            )
            embed.set_footer(text="Check '/market' for more details!")
            await announcement_channel.send(embed=embed)
            
    except Exception as e:
        print(f"Error announcing price changes: {e}")

def load_channel_settings():
    """Load channel restriction settings"""
    try:
        with open('data/channel_settings.json', 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_channel_settings(settings):
    """Save channel restriction settings"""
    os.makedirs('data', exist_ok=True)
    with open('data/channel_settings.json', 'w') as f:
        json.dump(settings, f, indent=2)

@bot.tree.command(name="toggle", description="Manage SimCoin channel restrictions (Admin only)")
async def toggle_sim_channel(interaction: discord.Interaction,
                            action: Literal["status", "restrict", "unrestrict"] = "status",
                            channel: discord.TextChannel = None):
    """Toggle SimCoin channel restrictions"""
    member = interaction.user if isinstance(interaction.user, discord.Member) else None
    if not interaction.guild or not member or not member.guild_permissions.administrator:
        embed = discord.Embed(
            title="❌ Permission Denied",
            description="You need administrator permissions to use this command.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    guild_id = str(interaction.guild.id)
    settings = load_channel_settings()
    current_channel = settings.get(guild_id, {}).get('sim_channel')
    
    if action == "status":
        embed = discord.Embed(
            title="🔍 SimCoin Channel Status",
            color=0x3498db
        )
        
        if current_channel and interaction.guild:
            channel_obj = interaction.guild.get_channel(int(current_channel))
            if channel_obj:
                embed.description = f"SimCoin commands are restricted to {channel_obj.mention}"
                embed.add_field(
                    name="To Change",
                    value="• Use `/toggle unrestrict` to allow all channels\n• Use `/toggle restrict #channel` to change channel",
                    inline=False
                )
            else:
                embed.description = "SimCoin is restricted to a deleted channel. Use `/toggle unrestrict` to fix this."
        else:
            embed.description = "SimCoin commands are allowed in all channels"
            embed.add_field(
                name="To Restrict",
                value="Use `/toggle restrict #channel` to restrict commands to a specific channel",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)
    
    elif action == "restrict":
        if not channel:
            embed = discord.Embed(
                title="❌ Error",
                description="Please specify a channel to restrict SimCoin commands to.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if guild_id not in settings:
            settings[guild_id] = {}
        settings[guild_id]['sim_channel'] = str(channel.id)
        save_channel_settings(settings)
        
        embed = discord.Embed(
            title="✅ Channel Restricted",
            description=f"SimCoin commands are now restricted to {channel.mention}",
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed)
    
    elif action == "unrestrict":
        if guild_id in settings and 'sim_channel' in settings[guild_id]:
            del settings[guild_id]['sim_channel']
            save_channel_settings(settings)
            
            embed = discord.Embed(
                title="✅ Channel Unrestricted",
                description="SimCoin commands are now allowed in all channels",
                color=0x00ff00
            )
        else:
            embed = discord.Embed(
                title="ℹ️ No Change",
                description="SimCoin commands were already allowed in all channels",
                color=0x3498db
            )
        
        await interaction.response.send_message(embed=embed)





@bot.tree.command(name="updates", description="View recent SimCoin bot updates")
async def updates_slash(interaction: discord.Interaction):
    """Display recent bot updates"""
    embed = discord.Embed(
        title="📋 SimCoin Bot - Recent Updates",
        description="Here are the latest features and improvements!",
        color=0x00ff88
    )
    
    embed.add_field(
        name="🆕 Latest Updates (v2.5)",
        value=(
            "• **Enhanced Market System** - Auto crashes, pumps, and volatility\n"
            "• **Channel Restrictions** - `/toggle` to limit bot to specific channels\n"
            "• **Advanced Redeem Codes** - Single-use and limited redemption codes\n"
            "• **Jail System** - Get caught stealing? Go to jail for 20 minutes!\n"
            "• **Admin Market Boost** - Special admin-only market manipulation\n"
            "• **Bot Status Webhooks** - Real-time bot status notifications"
        ),
        inline=False
    )
    
    embed.add_field(
        name="🔧 Recent Fixes",
        value=(
            "• Fixed `rob` command functionality\n"
            "• Fixed `bot info` command\n"
            "• Fixed `invite` and `support` commands\n"
            "• Fixed `leaderboard` display\n"
            "• Improved error handling across all commands\n"
            "• Made all commands case-insensitive"
        ),
        inline=False
    )
    
    embed.add_field(
        name="🎯 Enhanced Features",
        value=(
            "• **Market Crashes** affect properties, jobs, and banking\n"
            "• **Improved Stealing** - 2-5% money theft with jail risk\n"
            "• **Better Marriage System** - Proper proposal acceptance\n"
            "• **Advanced Banking** - Loan defaults and tax collection\n"
            "• **Global Events** - Coin rain, double XP, and more"
        ),
        inline=False
    )
    
    embed.add_field(
        name="🚀 Coming Soon",
        value=(
            "• Seasonal events and limited-time content\n"
            "• Advanced property management\n"
            "• Guild competitions and tournaments\n"
            "• Custom user achievements system\n"
            "• Premium features and cosmetics"
        ),
        inline=False
    )
    
    embed.set_footer(text="SimCoin v2.5 - More updates coming soon!")
    await interaction.response.send_message(embed=embed)

async def load_cogs():
    """Load all bot cogs"""
    cogs_to_load = [
        'cogs.core',
        'cogs.economy',
        'cogs.market',
        'cogs.property',
        'cogs.games',
        'cogs.social',
        'cogs.utility',
        'cogs.crime',
        'cogs.admin',
        'cogs.invite',
        'cogs.legal'
    ]
    
    for cog in cogs_to_load:
        try:
            await bot.load_extension(cog)
            print(f"✅ Loaded {cog}")
        except Exception as e:
            print(f"❌ Failed to load {cog}: {e}")
            continue

async def main():
    """Main bot startup function"""
    # Load all cogs before starting the bot
    await load_cogs()
    
    # Get bot token from environment variable
async def main():
    # Hardcoded token for testing
    token = ""  # <-- replace with your actual bot token

    if not token:
        print("❌ No bot token provided!")
        return

    try:
        await bot.start(token)
    except KeyboardInterrupt:
        print("\n🛑 Bot shutdown requested by user")
    except Exception as e:
        print(f"❌ Bot startup failed: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

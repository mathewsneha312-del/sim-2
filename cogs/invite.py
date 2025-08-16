import discord
from discord.ext import commands
from discord import app_commands
import json
import os

class InviteCommands(commands.Cog):
    """Invite and support related commands"""
    
    def __init__(self, bot):
        self.bot = bot
        
    def check_channel_permission(self, interaction_or_message):
        """Check if commands are allowed in this channel"""
        guild_id = None
        channel_id = None
        
        if hasattr(interaction_or_message, 'guild') and interaction_or_message.guild:
            guild_id = str(interaction_or_message.guild.id)
            if hasattr(interaction_or_message, 'channel'):
                channel_id = str(interaction_or_message.channel.id)
            elif hasattr(interaction_or_message, 'channel_id'):
                channel_id = str(interaction_or_message.channel_id)
        
        if not guild_id:
            return True
        
        try:
            with open('data/channel_settings.json', 'r') as f:
                settings = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return True
        
        restricted_channel = settings.get(guild_id, {}).get('sim_channel')
        if restricted_channel and channel_id != restricted_channel:
            return False
        
        return True
    
    @app_commands.command(name="invite", description="Get the bot invite link")
    async def invite_slash(self, interaction: discord.Interaction):
        """Bot invite command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if not self.bot.user:
            embed = discord.Embed(
                title="❌ Bot Information Unavailable",
                description="Unable to generate invite link at this time.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Generate bot invite URL with necessary permissions
        bot_id = self.bot.user.id
        permissions = discord.Permissions()
        permissions.send_messages = True
        permissions.embed_links = True
        permissions.use_external_emojis = True
        permissions.add_reactions = True
        permissions.read_message_history = True
        permissions.use_slash_commands = True
        permissions.manage_messages = True
        
        invite_url = f"https://discord.com/api/oauth2/authorize?client_id={bot_id}&permissions={permissions.value}&scope=bot%20applications.commands"
        
        embed = discord.Embed(
            title="🤖 Invite SimCoin Bot",
            description="Add SimCoin to your server and start building your virtual economy!",
            color=0x3498db
        )
        
        embed.add_field(
            name="🔗 Invite Link",
            value=f"[Click here to invite SimCoin]({invite_url})",
            inline=False
        )
        
        embed.add_field(
            name="✨ What SimCoin Offers",
            value=(
                "• 💰 Virtual cryptocurrency trading\n"
                "• 🏘️ Property investment system\n"
                "• 🎮 Casino games and gambling\n"
                "• 👥 Social features and marriage\n"
                "• 💼 Jobs and mining system\n"
                "• 📈 Dynamic market with real-time events\n"
                "• 🌐 REST API for integrations\n"
                "• 🔧 Admin management tools"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🚀 Getting Started",
            value=(
                "1. Add the bot to your server\n"
                "2. Use `/start` to create your account\n"
                "3. Try `/help` to see all commands\n"
                "4. Use `/work` to start earning money\n"
                "5. Check `/market` for crypto prices"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔧 Bot Permissions",
            value=(
                "• Send Messages\n"
                "• Embed Links\n"
                "• Use External Emojis\n"
                "• Add Reactions\n"
                "• Read Message History\n"
                "• Use Slash Commands"
            ),
            inline=True
        )
        
        embed.add_field(
            name="💡 Pro Tips",
            value=(
                "• Use `/toggle restrict #channel` to limit bot to specific channels\n"
                "• Check `/updates` for the latest features\n"
                "• Join our support server for help and updates"
            ),
            inline=True
        )
        
        embed.set_thumbnail(url=self.bot.user.avatar.url if self.bot.user.avatar else self.bot.user.default_avatar.url)
        embed.set_footer(text=f"SimCoin v2.5 | Currently in {len(self.bot.guilds)} servers")
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="support", description="Get support server information")
    async def support_slash(self, interaction: discord.Interaction):
        """Support server command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Support server invite (can be set via environment variable)
        support_server = os.getenv('SUPPORT_SERVER', 'https://discord.gg/simcoin')
        
        embed = discord.Embed(
            title="🆘 SimCoin Support",
            description="Need help with SimCoin? We're here to assist you!",
            color=0x3498db
        )
        
        embed.add_field(
            name="🏛️ Official Support Server",
            value=f"[Join our Discord server]({support_server})",
            inline=False
        )
        
        embed.add_field(
            name="📚 Quick Help",
            value=(
                "• Use `/help` for command list\n"
                "• Use `/start` if you're new\n"
                "• Use `/botinfo` for bot statistics\n"
                "• Use `/updates` for recent changes"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🔧 Common Issues",
            value=(
                "• **Commands not working?** Check channel restrictions with `/toggle status`\n"
                "• **Bot not responding?** Make sure it has proper permissions\n"
                "• **Lost progress?** Your data is safely stored and persistent"
            ),
            inline=False
        )
        
        embed.add_field(
            name="📞 Contact Methods",
            value=(
                "🎮 Discord Support Server (Recommended)\n"
                "📧 Support via bot DMs\n"
                "🐛 Bug reports welcome\n"
                "💡 Feature suggestions accepted"
            ),
            inline=True
        )
        
        embed.add_field(
            name="⚡ Quick Solutions",
            value=(
                "**Economy Reset:** Never happens automatically\n"
                "**Data Loss:** Backup systems in place\n"
                "**Performance:** Optimized for speed\n"
                "**Updates:** Announced in support server"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🌟 What We Offer",
            value=(
                "• ✅ 24/7 bot uptime\n"
                "• ✅ Regular feature updates\n"
                "• ✅ Community events\n"
                "• ✅ Bug fixes and improvements\n"
                "• ✅ Helpful community\n"
                "• ✅ Developer support"
            ),
            inline=False
        )
        
        if self.bot.user:
            embed.set_thumbnail(url=self.bot.user.avatar.url if self.bot.user.avatar else self.bot.user.default_avatar.url)
        
        embed.set_footer(text="We're committed to providing the best SimCoin experience!")
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="vote", description="Vote for SimCoin and earn rewards")
    async def vote_slash(self, interaction: discord.Interaction):
        """Vote command with rewards"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Bot listing sites (can be customized)
        vote_sites = [
            {
                "name": "Top.gg",
                "url": "https://top.gg/bot/YOUR_BOT_ID/vote",
                "reward": "$500 + 50 XP"
            },
            {
                "name": "Discord Bot List",
                "url": "https://discordbotlist.com/bots/YOUR_BOT_ID/upvote",
                "reward": "$300 + 30 XP"
            },
            {
                "name": "Bots on Discord",
                "url": "https://bots.ondiscord.xyz/bots/YOUR_BOT_ID/review",
                "reward": "$400 + 40 XP"
            }
        ]
        
        embed = discord.Embed(
            title="🗳️ Vote for SimCoin",
            description="Support SimCoin by voting on bot listing sites and earn rewards!",
            color=0x9b59b6
        )
        
        for site in vote_sites:
            embed.add_field(
                name=f"📊 {site['name']}",
                value=f"[Vote Here]({site['url']})\n💰 Reward: {site['reward']}",
                inline=True
            )
        
        embed.add_field(
            name="🎁 Voting Benefits",
            value=(
                "• 💰 Instant money rewards\n"
                "• ⭐ Experience points\n"
                "• 🏆 Support the bot's growth\n"
                "• 📈 Help us reach more servers\n"
                "• 🌟 Unlock special features (coming soon)\n"
                "• 💎 VIP status (future update)"
            ),
            inline=False
        )
        
        embed.add_field(
            name="⏰ Vote Timing",
            value=(
                "• Most sites allow voting every 12-24 hours\n"
                "• Rewards are processed automatically\n"
                "• Check back daily for maximum rewards\n"
                "• Vote streaks may unlock bonus rewards"
            ),
            inline=False
        )
        
        embed.add_field(
            name="💡 Why Vote?",
            value=(
                "Voting helps SimCoin grow and reach more users! "
                "The more people discover our bot, the more vibrant "
                "our economy becomes. Plus, you get rewarded for helping out!"
            ),
            inline=False
        )
        
        embed.set_footer(text="Thank you for supporting SimCoin! 💙")
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="about", description="Learn about SimCoin bot")
    async def about_slash(self, interaction: discord.Interaction):
        """About the bot"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        embed = discord.Embed(
            title="ℹ️ About SimCoin",
            description="The ultimate Discord cryptocurrency simulation bot",
            color=0x3498db
        )
        
        embed.add_field(
            name="🎯 Mission",
            value=(
                "SimCoin provides a comprehensive virtual economy experience "
                "where users can trade cryptocurrencies, invest in properties, "
                "play games, and interact socially - all within Discord!"
            ),
            inline=False
        )
        
        embed.add_field(
            name="⚡ Core Features",
            value=(
                "💰 **Virtual Economy** - Work, earn, and spend virtual money\n"
                "📈 **Crypto Trading** - Buy and sell cryptocurrencies with dynamic prices\n"
                "🏘️ **Real Estate** - Invest in properties for passive income\n"
                "🎮 **Gaming** - Blackjack, slots, lottery, and more\n"
                "👥 **Social** - Marriage, gifting, and reputation systems"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔧 Technical Features",
            value=(
                "🌐 **REST API** - External integrations supported\n"
                "📊 **Real-time Events** - Market crashes, pumps, and special events\n"
                "🔄 **Auto-updating** - Prices and events change automatically\n"
                "💾 **Persistent Data** - Your progress is always saved\n"
                "🛡️ **Secure** - Anti-abuse measures and rate limiting"
            ),
            inline=False
        )
        
        embed.add_field(
            name="📊 Statistics",
            value=(
                f"🏛️ Servers: {len(self.bot.guilds)}\n"
                f"👥 Total Users: Available via `/botinfo`\n"
                f"📈 Version: v2.5\n"
                f"🐍 Python: discord.py framework\n"
                f"⚡ Uptime: Check `/ping` for status"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🚀 Getting Started",
            value=(
                "1. Use `/start` to create your account\n"
                "2. Try `/work` to earn your first money\n"
                "3. Check `/market` for crypto prices\n"
                "4. Use `/help` for all commands\n"
                "5. Join our community with `/support`"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🎖️ Credits",
            value=(
                "**Developer:** SimCoin Team\n"
                "**Framework:** Discord.py\n"
                "**Hosting:** Professional hosting\n"
                "**Community:** Amazing users like you!\n"
                "**Special Thanks:** Beta testers and contributors"
            ),
            inline=False
        )
        
        if self.bot.user:
            embed.set_thumbnail(url=self.bot.user.avatar.url if self.bot.user.avatar else self.bot.user.default_avatar.url)
        
        embed.set_footer(text="Made with ❤️ for the Discord community")
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(InviteCommands(bot))

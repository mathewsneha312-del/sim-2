import discord
from discord.ext import commands
from discord import app_commands
import json
from datetime import datetime

class LegalCommands(commands.Cog):
    """Legal and policy related commands"""
    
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
    
    @app_commands.command(name="terms", description="View Terms of Service")
    async def terms_slash(self, interaction: discord.Interaction):
        """Terms of Service command"""
        embed = discord.Embed(
            title="📜 SimCoin Terms of Service",
            description="Please read our Terms of Service carefully",
            color=0x34495e
        )
        
        embed.add_field(
            name="1. 🎮 Service Description",
            value=(
                "SimCoin is a Discord bot that provides virtual economy simulation features. "
                "All currency, assets, and items within the bot are virtual and have no real-world value."
            ),
            inline=False
        )
        
        embed.add_field(
            name="2. 👤 User Conduct",
            value=(
                "• Do not exploit bugs or glitches\n"
                "• Do not use multiple accounts to gain unfair advantages\n"
                "• Do not attempt to hack or manipulate the bot\n"
                "• Be respectful to other users\n"
                "• Follow Discord's Terms of Service"
            ),
            inline=False
        )
        
        embed.add_field(
            name="3. 💰 Virtual Currency",
            value=(
                "• All SimCoin currency is virtual and has no real-world value\n"
                "• We do not exchange virtual currency for real money\n"
                "• Virtual currency cannot be transferred outside the bot\n"
                "• We reserve the right to modify balances to fix bugs or abuse"
            ),
            inline=False
        )
        
        embed.add_field(
            name="4. 📊 Data Collection",
            value=(
                "• We collect Discord user IDs for functionality\n"
                "• Game data is stored to provide service continuity\n"
                "• We do not collect personal information beyond Discord data\n"
                "• Data is used solely for bot functionality"
            ),
            inline=False
        )
        
        embed.add_field(
            name="5. 🛡️ Service Availability",
            value=(
                "• Service is provided 'as is' without warranties\n"
                "• We may modify or discontinue features at any time\n"
                "• Downtime may occur for maintenance or technical issues\n"
                "• We are not responsible for data loss during service issues"
            ),
            inline=False
        )
        
        embed.add_field(
            name="6. ⚖️ Enforcement",
            value=(
                "• Violations may result in account suspension or data reset\n"
                "• We reserve the right to ban users who violate terms\n"
                "• Appeals can be made through our support server\n"
                "• Decisions are made at our discretion"
            ),
            inline=False
        )
        
        embed.add_field(
            name="7. 📝 Changes to Terms",
            value=(
                "• Terms may be updated without prior notice\n"
                "• Continued use constitutes acceptance of new terms\n"
                "• Major changes will be announced in our support server\n"
                "• Check this command periodically for updates"
            ),
            inline=False
        )
        
        embed.set_footer(text=f"Last updated: {datetime.now().strftime('%Y-%m-%d')} | By using SimCoin, you agree to these terms")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="privacy", description="View Privacy Policy")
    async def privacy_slash(self, interaction: discord.Interaction):
        """Privacy Policy command"""
        embed = discord.Embed(
            title="🔒 SimCoin Privacy Policy",
            description="Your privacy matters to us. Here's how we handle your data.",
            color=0x27ae60
        )
        
        embed.add_field(
            name="1. 📊 Data We Collect",
            value=(
                "**Discord Information:**\n"
                "• Discord User ID (for identification)\n"
                "• Username and discriminator (for display)\n"
                "• Guild memberships (where bot is present)\n\n"
                "**Game Data:**\n"
                "• Virtual currency balances\n"
                "• Game statistics and progress\n"
                "• Transaction history within the bot\n"
                "• Settings and preferences"
            ),
            inline=False
        )
        
        embed.add_field(
            name="2. 🎯 How We Use Your Data",
            value=(
                "• **Core Functionality:** Provide bot services and maintain game state\n"
                "• **User Experience:** Remember your preferences and settings\n"
                "• **Anti-Abuse:** Detect and prevent exploitation or cheating\n"
                "• **Statistics:** Generate anonymous usage statistics\n"
                "• **Support:** Provide customer support when requested"
            ),
            inline=False
        )
        
        embed.add_field(
            name="3. 🔐 Data Storage & Security",
            value=(
                "• Data is stored securely on protected servers\n"
                "• We use industry-standard security practices\n"
                "• Access is limited to essential bot operations\n"
                "• Regular backups are maintained for data integrity\n"
                "• No data is sold or shared with third parties"
            ),
            inline=False
        )
        
        embed.add_field(
            name="4. 🚫 Data We Don't Collect",
            value=(
                "• Private messages or DMs\n"
                "• Messages in servers (unless using commands)\n"
                "• Personal information beyond Discord data\n"
                "• Real financial information\n"
                "• Location data or IP addresses (beyond Discord's provision)"
            ),
            inline=False
        )
        
        embed.add_field(
            name="5. 👤 Your Rights",
            value=(
                "• **Access:** Request a copy of your data\n"
                "• **Deletion:** Request deletion of your account data\n"
                "• **Correction:** Request correction of inaccurate data\n"
                "• **Portability:** Receive your data in a standard format\n"
                "• **Opt-out:** Stop using the bot to end data collection"
            ),
            inline=False
        )
        
        embed.add_field(
            name="6. 🔄 Data Retention",
            value=(
                "• Active account data is kept while you use the bot\n"
                "• Inactive accounts may be archived after 1 year\n"
                "• Deleted accounts are removed within 30 days\n"
                "• Backups may retain data for up to 90 days\n"
                "• Legal requirements may extend retention periods"
            ),
            inline=False
        )
        
        embed.add_field(
            name="7. 📞 Contact & Requests",
            value=(
                "For privacy-related requests or questions:\n"
                "• Use `/support` for our support server\n"
                "• DM the bot for automated requests\n"
                "• Allow up to 30 days for data requests\n"
                "• Identity verification may be required"
            ),
            inline=False
        )
        
        embed.set_footer(text=f"Last updated: {datetime.now().strftime('%Y-%m-%d')} | We respect your privacy")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="rules", description="View bot rules and guidelines")
    async def rules_slash(self, interaction: discord.Interaction):
        """Bot rules command"""
        embed = discord.Embed(
            title="📋 SimCoin Rules & Guidelines",
            description="Follow these rules to ensure a fair and fun experience for everyone",
            color=0xe67e22
        )
        
        embed.add_field(
            name="🚫 Prohibited Actions",
            value=(
                "• **Multi-accounting:** Using multiple Discord accounts\n"
                "• **Bug Exploitation:** Abusing glitches for unfair advantage\n"
                "• **Bot Abuse:** Spamming commands or attempting to crash the bot\n"
                "• **Account Sharing:** Sharing login credentials with others\n"
                "• **Real Money Trading:** Exchanging virtual currency for real money"
            ),
            inline=False
        )
        
        embed.add_field(
            name="✅ Encouraged Behavior",
            value=(
                "• **Fair Play:** Use the bot as intended\n"
                "• **Report Bugs:** Help us improve by reporting issues\n"
                "• **Help Others:** Assist new users with questions\n"
                "• **Provide Feedback:** Share suggestions for improvements\n"
                "• **Respect Others:** Be kind and respectful in all interactions"
            ),
            inline=False
        )
        
        embed.add_field(
            name="⚖️ Consequences",
            value=(
                "**Minor Violations:**\n"
                "• Warning messages\n"
                "• Temporary command cooldowns\n"
                "• Loss of virtual currency\n\n"
                "**Major Violations:**\n"
                "• Account suspension (temporary)\n"
                "• Data reset\n"
                "• Permanent ban from the bot"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🎮 Gaming Guidelines",
            value=(
                "• **Gambling:** Use responsibly, it's just virtual currency\n"
                "• **Trading:** Honor your commitments in social trades\n"
                "• **Competition:** Play fairly in leaderboards and events\n"
                "• **Cooperation:** Work together in multiplayer features\n"
                "• **Economy:** Don't manipulate markets through abuse"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🛠️ Technical Guidelines",
            value=(
                "• **Rate Limits:** Respect command cooldowns\n"
                "• **Performance:** Don't overload the bot with requests\n"
                "• **Updates:** Be patient during maintenance periods\n"
                "• **Features:** Use features as intended\n"
                "• **Feedback:** Report issues through proper channels"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔍 Reporting Violations",
            value=(
                "If you encounter rule violations:\n"
                "• Use `/support` to access our support server\n"
                "• Provide evidence (screenshots, user IDs)\n"
                "• Be specific about the violation\n"
                "• Don't take justice into your own hands"
            ),
            inline=False
        )
        
        embed.add_field(
            name="📞 Appeals Process",
            value=(
                "If you believe you were wrongly penalized:\n"
                "• Join our support server\n"
                "• Provide your Discord ID and details\n"
                "• Be honest about the situation\n"
                "• Wait patiently for review"
            ),
            inline=False
        )
        
        embed.set_footer(text="By using SimCoin, you agree to follow these rules")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="disclaimer", description="View important disclaimers")
    async def disclaimer_slash(self, interaction: discord.Interaction):
        """Disclaimer command"""
        embed = discord.Embed(
            title="⚠️ SimCoin Disclaimers",
            description="Important information about using SimCoin",
            color=0xf39c12
        )
        
        embed.add_field(
            name="🎮 Virtual Nature",
            value=(
                "**SimCoin is entirely virtual and for entertainment purposes only.**\n\n"
                "• No real money or cryptocurrency is involved\n"
                "• Virtual currency has no real-world value\n"
                "• All transactions are simulated\n"
                "• This is not financial advice or real trading"
            ),
            inline=False
        )
        
        embed.add_field(
            name="💸 No Real Money Exchange",
            value=(
                "**We do not facilitate real money transactions.**\n\n"
                "• Virtual currency cannot be converted to real money\n"
                "• We do not accept payments for virtual currency\n"
                "• Any claims of real money exchange are false\n"
                "• Report any such offers to our support team"
            ),
            inline=False
        )
        
        embed.add_field(
            name="📊 Educational Purpose",
            value=(
                "**SimCoin may help users learn about:**\n\n"
                "• Basic economic concepts\n"
                "• Virtual trading mechanics\n"
                "• Risk management in games\n"
                "• Market volatility simulation\n\n"
                "**However, this does not constitute financial education or advice.**"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔒 Service Limitations",
            value=(
                "**We cannot guarantee:**\n\n"
                "• 100% uptime or availability\n"
                "• Permanent data storage\n"
                "• Unchanging features or rules\n"
                "• Compatibility with all Discord updates\n"
                "• Error-free operation at all times"
            ),
            inline=False
        )
        
        embed.add_field(
            name="👤 User Responsibility",
            value=(
                "**Users are responsible for:**\n\n"
                "• Following Discord's Terms of Service\n"
                "• Using the bot appropriately\n"
                "• Not sharing account information\n"
                "• Reporting bugs and issues responsibly\n"
                "• Understanding the virtual nature of the service"
            ),
            inline=False
        )
        
        embed.add_field(
            name="⚖️ Legal Disclaimers",
            value=(
                "• SimCoin is not licensed financial software\n"
                "• We are not responsible for user decisions\n"
                "• Virtual losses do not constitute real losses\n"
                "• Users must comply with local laws\n"
                "• Disputes are resolved through Discord/our support"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔄 Changes and Updates",
            value=(
                "• Features may be added, modified, or removed\n"
                "• Economic balance changes may occur\n"
                "• User data may be reset if necessary\n"
                "• Terms and policies may be updated\n"
                "• Major changes will be announced when possible"
            ),
            inline=False
        )
        
        embed.set_footer(text="Use SimCoin responsibly and have fun!")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="gdpr", description="GDPR data request information")
    async def gdpr_slash(self, interaction: discord.Interaction):
        """GDPR data request information"""
        embed = discord.Embed(
            title="🇪🇺 GDPR Data Rights",
            description="Information about your data rights under GDPR",
            color=0x3498db
        )
        
        embed.add_field(
            name="📊 Your Data Rights",
            value=(
                "Under GDPR, you have the right to:\n\n"
                "• **Access** your personal data\n"
                "• **Rectify** inaccurate data\n"
                "• **Erase** your data ('right to be forgotten')\n"
                "• **Restrict** processing of your data\n"
                "• **Data portability** (receive your data)\n"
                "• **Object** to data processing"
            ),
            inline=False
        )
        
        embed.add_field(
            name="📋 Data We Store",
            value=(
                "For your SimCoin account:\n"
                "• Discord User ID\n"
                "• Game progress and statistics\n"
                "• Virtual currency balances\n"
                "• Transaction history\n"
                "• Settings and preferences\n"
                "• Command usage logs (anonymized)"
            ),
            inline=False
        )
        
        embed.add_field(
            name="📞 Making a Request",
            value=(
                "To exercise your GDPR rights:\n\n"
                "1. Join our support server: `/support`\n"
                "2. Open a ticket or DM a moderator\n"
                "3. Provide your Discord ID for verification\n"
                "4. Specify which right you want to exercise\n"
                "5. We'll respond within 30 days"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔍 Data Access Request",
            value=(
                "Request includes:\n"
                "• All stored personal data\n"
                "• Data processing purposes\n"
                "• Data retention periods\n"
                "• Your rights information\n"
                "• Machine-readable format when possible"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🗑️ Data Deletion Request",
            value=(
                "We will delete:\n"
                "• Your game account data\n"
                "• Associated transaction history\n"
                "• Personal preferences\n"
                "• Most logs containing your ID\n"
                "• Backup data (within 90 days)"
            ),
            inline=True
        )
        
        embed.add_field(
            name="⚖️ Legal Basis",
            value=(
                "We process your data based on:\n"
                "• **Legitimate interest** (providing bot services)\n"
                "• **Consent** (using the bot voluntarily)\n"
                "• **Contract** (Discord Terms of Service)\n"
                "Data processing is limited to stated purposes only."
            ),
            inline=False
        )
        
        embed.add_field(
            name="📧 Contact Information",
            value=(
                "**Data Protection Contact:**\n"
                "• Support Server: `/support`\n"
                "• Response Time: Up to 30 days\n"
                "• Language: English\n"
                "• Verification: Discord ID required"
            ),
            inline=False
        )
        
        embed.set_footer(text="We respect your privacy rights under GDPR")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(LegalCommands(bot))

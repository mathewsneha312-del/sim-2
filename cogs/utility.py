import discord
from discord.ext import commands
from discord import app_commands
import json
import aiohttp
import psutil
import os
from datetime import datetime
from utils.data_manager import DataManager

class UtilityCommands(commands.Cog):
    """Utility and information commands"""
    
    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
        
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
    
    @app_commands.command(name="botinfo", description="View bot information and statistics")
    async def botinfo_slash(self, interaction: discord.Interaction):
        """Bot information command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Get bot statistics
        all_users = self.data_manager.get_all_users()
        prices = self.data_manager.load_prices()
        
        # Calculate total economy
        total_balance = sum(user.get('balance', 0) for user in all_users.values())
        total_bank = sum(user.get('bank', 0) for user in all_users.values())
        total_economy = total_balance + total_bank
        
        # System information
        process = psutil.Process()
        memory_usage = process.memory_info().rss / 1024 / 1024  # MB
        cpu_usage = process.cpu_percent()
        
        # Bot uptime (approximate)
        uptime = datetime.now() - datetime.fromtimestamp(process.create_time())
        uptime_str = f"{uptime.days}d {uptime.seconds//3600}h {(uptime.seconds%3600)//60}m"
        
        embed = discord.Embed(
            title="🤖 SimCoin Bot Information",
            description="Comprehensive cryptocurrency ecosystem simulation bot",
            color=0x3498db
        )
        
        embed.set_thumbnail(url=self.bot.user.avatar.url if self.bot.user.avatar else self.bot.user.default_avatar.url)
        
        # Bot Statistics
        embed.add_field(
            name="📊 Bot Statistics",
            value=(
                f"🏛️ Guilds: {len(self.bot.guilds)}\n"
                f"👥 Total Users: {len(all_users)}\n"
                f"💎 Cryptocurrencies: {len(prices)}\n"
                f"⏱️ Uptime: {uptime_str}"
            ),
            inline=True
        )
        
        # Economy Statistics
        embed.add_field(
            name="💰 Economy Statistics",
            value=(
                f"💵 Total Economy: ${total_economy:,.0f}\n"
                f"💳 Circulating: ${total_balance:,.0f}\n"
                f"🏦 Banked: ${total_bank:,.0f}\n"
                f"📈 Active Markets: {len(prices)}"
            ),
            inline=True
        )
        
        # System Performance
        embed.add_field(
            name="⚡ System Performance",
            value=(
                f"🧠 Memory Usage: {memory_usage:.1f} MB\n"
                f"⚙️ CPU Usage: {cpu_usage:.1f}%\n"
                f"🐍 Python: {psutil.__version__}\n"
                f"🔷 Discord.py: {discord.__version__}"
            ),
            inline=True
        )
        
        # Features
        embed.add_field(
            name="🌟 Features",
            value=(
                "• 💰 Virtual Economy System\n"
                "• 📈 Dynamic Cryptocurrency Market\n"
                "• 🏘️ Property Investment System\n"
                "• 🎮 Casino Games & Gambling\n"
                "• 👥 Social Features & Marriage\n"
                "• 🔧 Admin Management Tools\n"
                "• 🌐 REST API Integration\n"
                "• 📊 Real-time Market Events"
            ),
            inline=False
        )
        
        # Links and Support
        embed.add_field(
            name="🔗 Links & Support",
            value=(
                "• Use `/invite` for bot invite link\n"
                "• Use `/support` for support server\n"
                "• Use `/help` for command help\n"
                "• Use `/updates` for recent changes"
            ),
            inline=False
        )
        
        embed.set_footer(text=f"SimCoin v2.5 | Created with Discord.py | Bot ID: {self.bot.user.id}")
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="serverinfo", description="View current server information")
    async def serverinfo_slash(self, interaction: discord.Interaction):
        """Server information command"""
        if not interaction.guild:
            embed = discord.Embed(
                title="❌ Server Only",
                description="This command can only be used in a server!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        guild = interaction.guild
        
        # Get server-specific user count
        all_users = self.data_manager.get_all_users()
        server_users = []
        
        for member in guild.members:
            if str(member.id) in all_users:
                server_users.append(all_users[str(member.id)])
        
        # Calculate server economy
        server_total_balance = sum(user.get('balance', 0) for user in server_users)
        server_total_bank = sum(user.get('bank', 0) for user in server_users)
        server_economy = server_total_balance + server_total_bank
        
        embed = discord.Embed(
            title=f"🏛️ {guild.name} Server Information",
            color=0x3498db
        )
        
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        
        # Basic Server Info
        embed.add_field(
            name="📊 Server Stats",
            value=(
                f"👑 Owner: {guild.owner.mention if guild.owner else 'Unknown'}\n"
                f"👥 Members: {guild.member_count}\n"
                f"📅 Created: {guild.created_at.strftime('%Y-%m-%d')}\n"
                f"🆔 Server ID: {guild.id}"
            ),
            inline=True
        )
        
        # SimCoin Stats for this server
        embed.add_field(
            name="💰 SimCoin Economy",
            value=(
                f"👤 Active Users: {len(server_users)}\n"
                f"💵 Total Economy: ${server_economy:,.0f}\n"
                f"💳 Circulating: ${server_total_balance:,.0f}\n"
                f"🏦 Banked: ${server_total_bank:,.0f}"
            ),
            inline=True
        )
        
        # Server Features
        features = []
        if guild.premium_tier > 0:
            features.append(f"💎 Boost Level {guild.premium_tier}")
        if guild.premium_subscription_count:
            features.append(f"🚀 {guild.premium_subscription_count} Boosts")
        if guild.verification_level:
            features.append(f"🛡️ Verification: {guild.verification_level.name.title()}")
        
        if features:
            embed.add_field(
                name="✨ Server Features",
                value="\n".join(features),
                inline=True
            )
        
        # Channel restrictions
        try:
            with open('data/channel_settings.json', 'r') as f:
                settings = json.load(f)
            
            restricted_channel = settings.get(str(guild.id), {}).get('sim_channel')
            if restricted_channel:
                channel = guild.get_channel(int(restricted_channel))
                if channel:
                    embed.add_field(
                        name="🔒 Channel Restrictions",
                        value=f"SimCoin commands restricted to {channel.mention}",
                        inline=False
                    )
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        
        embed.set_footer(text=f"Use /toggle to manage channel restrictions")
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="ping", description="Check bot latency")
    async def ping_slash(self, interaction: discord.Interaction):
        """Ping command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Calculate latency
        latency = round(self.bot.latency * 1000)
        
        # Determine color based on latency
        if latency < 100:
            color = 0x00ff00  # Green - Good
            status = "Excellent"
        elif latency < 200:
            color = 0xffff00  # Yellow - Okay
            status = "Good"
        elif latency < 500:
            color = 0xff9900  # Orange - Slow
            status = "Slow"
        else:
            color = 0xff0000  # Red - Very slow
            status = "Poor"
        
        embed = discord.Embed(
            title="🏓 Pong!",
            color=color
        )
        
        embed.add_field(
            name="📶 Latency",
            value=f"{latency}ms",
            inline=True
        )
        
        embed.add_field(
            name="📊 Status",
            value=status,
            inline=True
        )
        
        # API Response time (measure time to respond)
        start_time = datetime.now()
        await interaction.response.send_message(embed=embed)
        response_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Edit message to add response time
        embed.add_field(
            name="⚡ Response Time",
            value=f"{response_time:.0f}ms",
            inline=True
        )
        
        try:
            await interaction.edit_original_response(embed=embed)
        except:
            pass  # Don't error if edit fails
    
    @app_commands.command(name="economy_stats", description="View detailed economy statistics")
    async def economy_stats_slash(self, interaction: discord.Interaction):
        """Economy statistics command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        all_users = self.data_manager.get_all_users()
        prices = self.data_manager.load_prices()
        
        if not all_users:
            embed = discord.Embed(
                title="📊 Economy Statistics",
                description="No economic data available yet. Start using the bot to generate statistics!",
                color=0x3498db
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Calculate various statistics
        balances = [user.get('balance', 0) for user in all_users.values()]
        bank_balances = [user.get('bank', 0) for user in all_users.values()]
        levels = [user.get('level', 1) for user in all_users.values()]
        total_earned = [user.get('total_earned', 0) for user in all_users.values()]
        total_spent = [user.get('total_spent', 0) for user in all_users.values()]
        
        # Portfolio values
        portfolio_values = []
        for user in all_users.values():
            portfolio = user.get('portfolio', {})
            value = 0
            for coin, amount in portfolio.items():
                if coin in prices:
                    value += amount * prices[coin].get('price', 0)
            portfolio_values.append(value)
        
        # Statistics
        total_users = len(all_users)
        total_balance = sum(balances)
        total_bank = sum(bank_balances)
        total_portfolio = sum(portfolio_values)
        total_economy = total_balance + total_bank + total_portfolio
        
        avg_balance = total_balance / total_users if total_users > 0 else 0
        avg_bank = total_bank / total_users if total_users > 0 else 0
        avg_level = sum(levels) / total_users if total_users > 0 else 0
        
        richest_balance = max(balances) if balances else 0
        poorest_balance = min(balances) if balances else 0
        
        embed = discord.Embed(
            title="📊 SimCoin Economy Statistics",
            description="Comprehensive analysis of the SimCoin economy",
            color=0x3498db
        )
        
        # Overall Economy
        embed.add_field(
            name="🌍 Global Economy",
            value=(
                f"💵 Total Economy: ${total_economy:,.0f}\n"
                f"💳 Circulating: ${total_balance:,.0f}\n"
                f"🏦 Banked: ${total_bank:,.0f}\n"
                f"💎 Portfolios: ${total_portfolio:,.0f}"
            ),
            inline=True
        )
        
        # User Statistics
        embed.add_field(
            name="👥 User Statistics",
            value=(
                f"👤 Total Users: {total_users:,}\n"
                f"💰 Avg Balance: ${avg_balance:,.0f}\n"
                f"🏦 Avg Bank: ${avg_bank:,.0f}\n"
                f"📊 Avg Level: {avg_level:.1f}"
            ),
            inline=True
        )
        
        # Wealth Distribution
        embed.add_field(
            name="💎 Wealth Distribution",
            value=(
                f"🤑 Richest: ${richest_balance:,.0f}\n"
                f"💸 Poorest: ${poorest_balance:,.0f}\n"
                f"📈 Wealth Gap: ${richest_balance - poorest_balance:,.0f}\n"
                f"🎯 Median: ${sorted(balances)[len(balances)//2]:,.0f}" if balances else "N/A"
            ),
            inline=True
        )
        
        # Market Information
        if prices:
            total_market_cap = sum(coin.get('price', 0) for coin in prices.values())
            gaining_coins = sum(1 for coin in prices.values() if coin.get('price_change', 0) > 0)
            losing_coins = len(prices) - gaining_coins
            
            embed.add_field(
                name="📈 Market Overview",
                value=(
                    f"💰 Market Cap: ${total_market_cap:,.0f}\n"
                    f"📊 Cryptocurrencies: {len(prices)}\n"
                    f"📈 Gaining: {gaining_coins}\n"
                    f"📉 Losing: {losing_coins}"
                ),
                inline=True
            )
        
        # Economic Health Indicators
        activity_score = min(100, (total_users / 10) * 10)  # Simple activity metric
        wealth_equality = max(0, 100 - ((richest_balance - avg_balance) / avg_balance * 10)) if avg_balance > 0 else 50
        
        embed.add_field(
            name="🏥 Economic Health",
            value=(
                f"📊 Activity Score: {activity_score:.0f}/100\n"
                f"⚖️ Wealth Equality: {wealth_equality:.0f}/100\n"
                f"💹 Growth Rate: Stable\n"
                f"🎯 Status: {'Healthy' if activity_score > 50 else 'Growing'}"
            ),
            inline=True
        )
        
        # Additional metrics
        total_earned_sum = sum(total_earned)
        total_spent_sum = sum(total_spent)
        
        embed.add_field(
            name="💰 Transaction Volume",
            value=(
                f"📈 Total Earned: ${total_earned_sum:,.0f}\n"
                f"📉 Total Spent: ${total_spent_sum:,.0f}\n"
                f"💵 Net Flow: ${total_earned_sum - total_spent_sum:,.0f}\n"
                f"🔄 Velocity: {(total_spent_sum / total_economy * 100):.1f}%" if total_economy > 0 else "0%"
            ),
            inline=False
        )
        
        embed.set_footer(text=f"Data as of {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(UtilityCommands(bot))

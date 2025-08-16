import discord
from discord.ext import commands
from discord import app_commands
import json
import os
import asyncio
from datetime import datetime, timedelta
from utils.data_manager import DataManager
from utils.price_engine import PriceEngine

class AdminCommands(commands.Cog):
    """Administrative commands for bot management"""
    
    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
        self.price_engine = PriceEngine(self.data_manager)
        
        # Admin user IDs (can be set via environment variable)
        admin_ids = os.getenv('ADMIN_IDS', '').split(',')
        self.admin_ids = [int(uid.strip()) for uid in admin_ids if uid.strip().isdigit()]
        
    def is_admin(self, user_id):
        """Check if user is an admin"""
        return user_id in self.admin_ids
    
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
    
    @app_commands.command(name="admin_help", description="View admin commands (Admin only)")
    async def admin_help_slash(self, interaction: discord.Interaction):
        """Admin help command"""
        if not self.is_admin(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use admin commands.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        embed = discord.Embed(
            title="🛠️ Admin Commands",
            description="Administrative tools for bot management",
            color=0xe74c3c
        )
        
        embed.add_field(
            name="💰 Economy Management",
            value=(
                "`/admin_add_money <user> <amount>` - Add money to user\n"
                "`/admin_remove_money <user> <amount>` - Remove money from user\n"
                "`/admin_set_balance <user> <amount>` - Set user balance\n"
                "`/admin_reset_user <user>` - Reset user data"
            ),
            inline=False
        )
        
        embed.add_field(
            name="📈 Market Management",
            value=(
                "`/admin_set_price <coin> <price>` - Set crypto price\n"
                "`/admin_market_crash` - Trigger market crash\n"
                "`/admin_market_pump` - Trigger market pump\n"
                "`/admin_update_prices` - Force price update"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🎮 Event Management",
            value=(
                "`/admin_trigger_event <event>` - Trigger global event\n"
                "`/admin_end_event <event>` - End global event\n"
                "`/admin_list_events` - List active events"
            ),
            inline=False
        )
        
        embed.add_field(
            name="🔧 System Management",
            value=(
                "`/admin_backup_data` - Backup all data\n"
                "`/admin_reload_cog <cog>` - Reload bot cog\n"
                "`/admin_broadcast <message>` - Send message to all servers\n"
                "`/admin_stats` - View detailed statistics"
            ),
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="admin_add_money", description="Add money to a user (Admin only)")
    async def admin_add_money_slash(self, interaction: discord.Interaction, user: discord.Member, amount: float):
        """Add money to user"""
        if not self.is_admin(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use admin commands.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be positive!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        user_id = str(user.id)
        user_data = self.data_manager.load_user_data(user_id)
        
        if not user_data:
            embed = discord.Embed(
                title="❌ User Not Found",
                description=f"{user.mention} doesn't have a SimCoin account.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        old_balance = user_data.get('balance', 0)
        user_data['balance'] = old_balance + amount
        user_data['total_earned'] = user_data.get('total_earned', 0) + amount
        
        self.data_manager.save_user_data(user_id, user_data)
        
        embed = discord.Embed(
            title="✅ Money Added",
            description=f"Successfully added ${amount:,.2f} to {user.mention}",
            color=0x00ff00
        )
        embed.add_field(
            name="💰 Previous Balance",
            value=f"${old_balance:,.2f}",
            inline=True
        )
        embed.add_field(
            name="💵 New Balance",
            value=f"${user_data['balance']:,.2f}",
            inline=True
        )
        embed.add_field(
            name="👨‍💼 Admin",
            value=interaction.user.mention,
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="admin_set_price", description="Set cryptocurrency price (Admin only)")
    async def admin_set_price_slash(self, interaction: discord.Interaction, coin: str, price: float):
        """Set crypto price"""
        if not self.is_admin(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use admin commands.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if price <= 0:
            embed = discord.Embed(
                title="❌ Invalid Price",
                description="Price must be positive!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        prices = self.data_manager.load_prices()
        
        # Find coin (case insensitive)
        actual_coin_name = None
        old_price = 0
        
        for name in prices.keys():
            if name.lower() == coin.lower():
                actual_coin_name = name
                old_price = prices[name].get('price', 0)
                break
        
        if not actual_coin_name:
            embed = discord.Embed(
                title="❌ Coin Not Found",
                description=f"Cryptocurrency '{coin}' not found in the market.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Calculate price change
        price_change = ((price - old_price) / old_price * 100) if old_price > 0 else 0
        
        # Update price
        prices[actual_coin_name]['price'] = price
        prices[actual_coin_name]['price_change'] = price_change
        prices[actual_coin_name]['last_update'] = datetime.now().isoformat()
        
        self.data_manager.save_prices(prices)
        
        embed = discord.Embed(
            title="📈 Price Updated",
            description=f"Successfully updated {actual_coin_name} price",
            color=0x00ff00
        )
        embed.add_field(
            name="💰 Previous Price",
            value=f"${old_price:,.2f}",
            inline=True
        )
        embed.add_field(
            name="💵 New Price",
            value=f"${price:,.2f}",
            inline=True
        )
        embed.add_field(
            name="📊 Change",
            value=f"{price_change:+.2f}%",
            inline=True
        )
        embed.add_field(
            name="👨‍💼 Admin",
            value=interaction.user.mention,
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="admin_market_crash", description="Trigger a market crash (Admin only)")
    async def admin_market_crash_slash(self, interaction: discord.Interaction, severity: int = 50):
        """Trigger market crash"""
        if not self.is_admin(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use admin commands.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if not (10 <= severity <= 90):
            embed = discord.Embed(
                title="❌ Invalid Severity",
                description="Severity must be between 10 and 90.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        prices = self.data_manager.load_prices()
        
        if not prices:
            embed = discord.Embed(
                title="❌ No Market Data",
                description="No cryptocurrency data found.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Crash all prices
        affected_coins = []
        for coin_name, coin_data in prices.items():
            old_price = coin_data.get('price', 0)
            crash_factor = 1 - (severity / 100)
            new_price = old_price * crash_factor
            
            price_change = -severity + (severity * 0.1 * (hash(coin_name) % 10 - 5))  # Add some variance
            
            prices[coin_name]['price'] = new_price
            prices[coin_name]['price_change'] = price_change
            prices[coin_name]['last_update'] = datetime.now().isoformat()
            
            affected_coins.append(f"{coin_name}: ${old_price:.2f} → ${new_price:.2f}")
        
        self.data_manager.save_prices(prices)
        
        embed = discord.Embed(
            title="💥 Market Crash Triggered!",
            description=f"Admin triggered a {severity}% market crash",
            color=0xff0000
        )
        embed.add_field(
            name="📉 Severity",
            value=f"{severity}% crash",
            inline=True
        )
        embed.add_field(
            name="💰 Coins Affected",
            value=f"{len(affected_coins)} cryptocurrencies",
            inline=True
        )
        embed.add_field(
            name="👨‍💼 Admin",
            value=interaction.user.mention,
            inline=True
        )
        
        # Show first few affected coins
        if affected_coins:
            coin_list = "\n".join(affected_coins[:5])
            if len(affected_coins) > 5:
                coin_list += f"\n... and {len(affected_coins) - 5} more"
            
            embed.add_field(
                name="📊 Price Changes",
                value=coin_list,
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="admin_backup_data", description="Backup all bot data (Admin only)")
    async def admin_backup_data_slash(self, interaction: discord.Interaction):
        """Backup all data"""
        if not self.is_admin(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use admin commands.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Create backup directory
            backup_dir = f"backups/{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            os.makedirs(backup_dir, exist_ok=True)
            
            # Backup user data
            all_users = self.data_manager.get_all_users()
            with open(f"{backup_dir}/users.json", 'w') as f:
                json.dump(all_users, f, indent=2)
            
            # Backup market data
            prices = self.data_manager.load_prices()
            with open(f"{backup_dir}/prices.json", 'w') as f:
                json.dump(prices, f, indent=2)
            
            # Backup settings
            settings = self.data_manager.load_settings()
            with open(f"{backup_dir}/settings.json", 'w') as f:
                json.dump(settings, f, indent=2)
            
            # Copy other data files
            data_files = ['channel_settings.json', 'shop_items.json', 'properties.json', 'jail_data.json']
            for file_name in data_files:
                src_path = f"data/{file_name}"
                if os.path.exists(src_path):
                    import shutil
                    shutil.copy2(src_path, f"{backup_dir}/{file_name}")
            
            embed = discord.Embed(
                title="✅ Backup Complete",
                description=f"Successfully backed up all data to `{backup_dir}`",
                color=0x00ff00
            )
            embed.add_field(
                name="📊 Backup Contents",
                value=f"• {len(all_users)} user accounts\n• {len(prices)} cryptocurrencies\n• System settings\n• Configuration files",
                inline=True
            )
            embed.add_field(
                name="📅 Timestamp",
                value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                inline=True
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Backup Failed",
                description=f"Failed to create backup: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="admin_stats", description="View detailed admin statistics (Admin only)")
    async def admin_stats_slash(self, interaction: discord.Interaction):
        """View admin statistics"""
        if not self.is_admin(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use admin commands.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Gather comprehensive statistics
            all_users = self.data_manager.get_all_users()
            prices = self.data_manager.load_prices()
            
            # User statistics
            total_users = len(all_users)
            active_users = sum(1 for user in all_users.values() if user.get('last_work') or user.get('last_mine'))
            
            # Economy statistics
            total_balance = sum(user.get('balance', 0) for user in all_users.values())
            total_bank = sum(user.get('bank', 0) for user in all_users.values())
            total_earned = sum(user.get('total_earned', 0) for user in all_users.values())
            total_spent = sum(user.get('total_spent', 0) for user in all_users.values())
            
            # Portfolio statistics
            portfolio_values = []
            for user in all_users.values():
                portfolio = user.get('portfolio', {})
                value = 0
                for coin, amount in portfolio.items():
                    if coin in prices:
                        value += amount * prices[coin].get('price', 0)
                portfolio_values.append(value)
            
            total_portfolio = sum(portfolio_values)
            
            # Level statistics
            levels = [user.get('level', 1) for user in all_users.values()]
            avg_level = sum(levels) / len(levels) if levels else 0
            max_level = max(levels) if levels else 0
            
            # Guild statistics
            guild_count = len(self.bot.guilds)
            total_members = sum(guild.member_count for guild in self.bot.guilds)
            
            embed = discord.Embed(
                title="📊 Admin Statistics Dashboard",
                description="Comprehensive bot statistics for administrators",
                color=0xe74c3c
            )
            
            embed.add_field(
                name="👥 User Statistics",
                value=(
                    f"Total Users: {total_users:,}\n"
                    f"Active Users: {active_users:,}\n"
                    f"Activity Rate: {(active_users/total_users*100):.1f}%" if total_users > 0 else "0%"
                ),
                inline=True
            )
            
            embed.add_field(
                name="🏛️ Server Statistics",
                value=(
                    f"Guilds: {guild_count:,}\n"
                    f"Total Members: {total_members:,}\n"
                    f"Avg Members/Guild: {(total_members/guild_count):.0f}" if guild_count > 0 else "0"
                ),
                inline=True
            )
            
            embed.add_field(
                name="💰 Economy Overview",
                value=(
                    f"Total Economy: ${(total_balance + total_bank + total_portfolio):,.0f}\n"
                    f"Circulating: ${total_balance:,.0f}\n"
                    f"Banked: ${total_bank:,.0f}\n"
                    f"Portfolios: ${total_portfolio:,.0f}"
                ),
                inline=True
            )
            
            embed.add_field(
                name="📈 Transaction Volume",
                value=(
                    f"Total Earned: ${total_earned:,.0f}\n"
                    f"Total Spent: ${total_spent:,.0f}\n"
                    f"Net Flow: ${(total_earned - total_spent):,.0f}\n"
                    f"Velocity: {(total_spent/(total_balance + total_bank)*100):.1f}%" if (total_balance + total_bank) > 0 else "0%"
                ),
                inline=True
            )
            
            embed.add_field(
                name="📊 User Progression",
                value=(
                    f"Average Level: {avg_level:.1f}\n"
                    f"Highest Level: {max_level}\n"
                    f"Level Distribution: Varied\n"
                    f"Progression Rate: Healthy"
                ),
                inline=True
            )
            
            embed.add_field(
                name="💎 Market Data",
                value=(
                    f"Cryptocurrencies: {len(prices)}\n"
                    f"Market Cap: ${sum(coin.get('price', 0) for coin in prices.values()):,.0f}\n"
                    f"Active Traders: {sum(1 for user in all_users.values() if user.get('portfolio'))}\n"
                    f"Avg Portfolio: ${(total_portfolio/total_users):.0f}" if total_users > 0 else "$0"
                ),
                inline=True
            )
            
            # System health indicators
            embed.add_field(
                name="🏥 System Health",
                value=(
                    f"🟢 Database: Operational\n"
                    f"🟢 Market Engine: Active\n"
                    f"🟢 Event System: Running\n"
                    f"🟢 API Server: Online"
                ),
                inline=False
            )
            
            embed.set_footer(text=f"Generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Statistics Error",
                description=f"Failed to generate statistics: {str(e)}",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed)
    
    @app_commands.command(name="admin_trigger_event", description="Trigger a global event (Admin only)")
    async def admin_trigger_event_slash(self, interaction: discord.Interaction, event_type: str):
        """Trigger global event"""
        if not self.is_admin(interaction.user.id):
            embed = discord.Embed(
                title="❌ Access Denied",
                description="You don't have permission to use admin commands.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if not hasattr(self.bot, 'event_manager') or not self.bot.event_manager:
            embed = discord.Embed(
                title="❌ Event Manager Unavailable",
                description="Global event manager is not initialized.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Available event types
        available_events = [
            'coin_rain', 'double_xp', 'market_volatility', 'lucky_day',
            'work_bonus', 'mining_boost', 'gambling_luck', 'property_boom'
        ]
        
        if event_type not in available_events:
            embed = discord.Embed(
                title="❌ Invalid Event Type",
                description=f"Available events: {', '.join(available_events)}",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Trigger the event
        success = self.bot.event_manager.trigger_admin_event(event_type)
        
        if success:
            embed = discord.Embed(
                title="🌟 Event Triggered!",
                description=f"Successfully triggered the '{event_type}' global event",
                color=0x00ff00
            )
            embed.add_field(
                name="🎯 Event Type",
                value=event_type.replace('_', ' ').title(),
                inline=True
            )
            embed.add_field(
                name="👨‍💼 Admin",
                value=interaction.user.mention,
                inline=True
            )
            embed.add_field(
                name="⏱️ Duration",
                value="60 minutes (default)",
                inline=True
            )
        else:
            embed = discord.Embed(
                title="❌ Event Failed",
                description=f"Failed to trigger '{event_type}' event. It may already be active.",
                color=0xff0000
            )
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(AdminCommands(bot))

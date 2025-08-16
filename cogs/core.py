import discord
from discord.ext import commands
from discord import app_commands
import json
import os
from datetime import datetime, timedelta
from utils.data_manager import DataManager
from utils.cooldowns import CooldownManager
from utils.rate_limiter import RateLimiter

class CoreCommands(commands.Cog):
    """Core bot commands and functionality"""

    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
        self.cooldown_manager = CooldownManager()
        self.rate_limiter = RateLimiter()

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
            return True  # Allow in DMs

        try:
            with open('data/channel_settings.json', 'r') as f:
                settings = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return True  # Allow if no restrictions set

        restricted_channel = settings.get(guild_id, {}).get('sim_channel')
        if restricted_channel and channel_id != restricted_channel:
            return False

        return True

    @commands.command(name="start")
    async def start_prefix(self, ctx):
        """Start command (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        user_id = str(ctx.author.id)
        user_data = self.data_manager.load_user_data(user_id)

        if user_data:
            # Existing user
            embed = discord.Embed(
                title="👋 Welcome back to SimCoin!",
                description=f"You already have an account, {ctx.author.mention}!",
                color=0x3498db
            )
            embed.add_field(
                name="💰 Your Balance",
                value=f"${user_data.get('balance', 0):.2f}",
                inline=True
            )
            embed.add_field(
                name="🏦 Bank Balance",
                value=f"${user_data.get('bank', 0):.2f}",
                inline=True
            )
            embed.add_field(
                name="📊 Level",
                value=f"{user_data.get('level', 1)}",
                inline=True
            )
            embed.add_field(
                name="🎯 Quick Commands",
                value="• `sim help` - View all commands\n• `sim work` - Earn money\n• `sim market` - Check crypto prices\n• `sim shop` - Browse items",
                inline=False
            )
        else:
            # New user
            new_user_data = {
                "balance": 1000.0,
                "bank": 0.0,
                "level": 1,
                "xp": 0,
                "job": None,
                "last_work": None,
                "last_mine": None,
                "last_daily": None,
                "portfolio": {},
                "inventory": {},
                "properties": [],
                "marriage": None,
                "reputation": 0,
                "total_earned": 1000.0,
                "total_spent": 0.0,
                "created_at": datetime.now().isoformat()
            }

            self.data_manager.save_user_data(user_id, new_user_data)

            embed = discord.Embed(
                title="🎉 Welcome to SimCoin!",
                description=f"Welcome {ctx.author.mention}! Your account has been created.",
                color=0x00ff00
            )
            embed.add_field(
                name="💰 Starting Balance",
                value="$1,000.00",
                inline=True
            )
            embed.add_field(
                name="📊 Level",
                value="1",
                inline=True
            )
            embed.add_field(
                name="🚀 Getting Started",
                value="• Use `sim work` to earn money\n• Try `sim mine` to find crypto\n• Check `sim market` for prices\n• Visit `sim shop` to buy items",
                inline=False
            )
            embed.add_field(
                name="💡 Pro Tips",
                value="• Work every hour for steady income\n• Mine every 2 hours for crypto\n• Buy low, sell high in the market\n• Save money in the bank for interest",
                inline=False
            )

        embed.set_footer(text="Type 'sim help' for a complete list of commands!")
        await ctx.send(embed=embed)

    @app_commands.command(name="start", description="Start your SimCoin journey!")
    async def start_slash(self, interaction: discord.Interaction):
        """Start command for new users"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_id = str(interaction.user.id)
        user_data = self.data_manager.load_user_data(user_id)

        if user_data:
            # Existing user
            embed = discord.Embed(
                title="👋 Welcome back to SimCoin!",
                description=f"You already have an account, {interaction.user.mention}!",
                color=0x3498db
            )
            embed.add_field(
                name="💰 Your Balance",
                value=f"${user_data.get('balance', 0):.2f}",
                inline=True
            )
            embed.add_field(
                name="🏦 Bank Balance",
                value=f"${user_data.get('bank', 0):.2f}",
                inline=True
            )
            embed.add_field(
                name="📊 Level",
                value=f"{user_data.get('level', 1)}",
                inline=True
            )
            embed.add_field(
                name="🎯 Quick Commands",
                value="• `/help` - View all commands\n• `/work` - Earn money\n• `/market` - Check crypto prices\n• `/shop` - Browse items",
                inline=False
            )
        else:
            # New user
            new_user_data = {
                "balance": 1000.0,
                "bank": 0.0,
                "level": 1,
                "xp": 0,
                "job": None,
                "last_work": None,
                "last_mine": None,
                "last_daily": None,
                "portfolio": {},
                "inventory": {},
                "properties": [],
                "marriage": None,
                "reputation": 0,
                "total_earned": 1000.0,
                "total_spent": 0.0,
                "created_at": datetime.now().isoformat()
            }

            self.data_manager.save_user_data(user_id, new_user_data)

            embed = discord.Embed(
                title="🎉 Welcome to SimCoin!",
                description=f"Welcome {interaction.user.mention}! Your account has been created.",
                color=0x00ff00
            )
            embed.add_field(
                name="💰 Starting Balance",
                value="$1,000.00",
                inline=True
            )
            embed.add_field(
                name="📊 Level",
                value="1",
                inline=True
            )
            embed.add_field(
                name="🚀 Getting Started",
                value="• Use `/work` to earn money\n• Try `/mine` to find crypto\n• Check `/market` for prices\n• Visit `/shop` to buy items",
                inline=False
            )
            embed.add_field(
                name="💡 Pro Tips",
                value="• Work every hour for steady income\n• Mine every 2 hours for crypto\n• Buy low, sell high in the market\n• Save money in the bank for interest",
                inline=False
            )

        embed.set_footer(text="Type /help for a complete list of commands!")
        await interaction.response.send_message(embed=embed)

    @commands.command(name="help", aliases=['h'])
    async def help_prefix(self, ctx, *, command: str = None):
        """Help command (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        if command:
            # Show help for specific command
            embed = await self.get_command_help(command)
        else:
            # Show general help
            embed = await self.get_general_help()
        
        await ctx.send(embed=embed)

    @app_commands.command(name="help", description="View all available commands")
    async def help_slash(self, interaction: discord.Interaction, command: str = None):
        """Comprehensive help command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if command:
            # Show help for specific command
            embed = await self.get_command_help(command)
        else:
            # Show general help
            embed = await self.get_general_help()
        
        await interaction.response.send_message(embed=embed)

    async def get_general_help(self):
        """Get the general help embed"""
        embed = discord.Embed(
            title="📚 SimCoin Commands Help",
            description="Here are all available commands organized by category:",
            color=0x3498db
        )

        # Core Commands
        embed.add_field(
            name="🔧 Core Commands",
            value=(
                "`sim start` / `/start` - Start your SimCoin journey\n"
                "`sim help` / `/help` - Show this help message\n"
                "`sim profile [user]` / `/profile [user]` - View profile\n"
                "`sim leaderboard` / `/leaderboard` - View top users\n"
                "`sim daily` / `/daily` - Claim daily bonus"
            ),
            inline=False
        )

        # Economy Commands
        embed.add_field(
            name="💰 Economy Commands",
            value=(
                "`sim balance [user]` / `/balance [user]` - Check balance\n"
                "`sim work` / `/work` - Work for money\n"
                "`sim mine` / `/mine` - Mine cryptocurrency\n"
                "`sim shop` / `/shop` - Browse the shop\n"
                "`sim buy <item>` / `/buy <item>` - Buy shop items\n"
                "`sim inventory` / `/inventory` - View your items"
            ),
            inline=False
        )

        # Market Commands
        embed.add_field(
            name="📈 Market Commands",
            value=(
                "`sim market` / `/market` - View crypto prices\n"
                "`sim buy_crypto <coin> <amount>` / `/buy_crypto <coin> <amount>` - Buy crypto\n"
                "`sim sell_crypto <coin> <amount>` / `/sell_crypto <coin> <amount>` - Sell crypto\n"
                "`sim portfolio` / `/portfolio` - View your crypto\n"
                "`sim market_info <coin>` / `/market_info <coin>` - Detailed coin info"
            ),
            inline=False
        )

        # Banking Commands
        embed.add_field(
            name="🏦 Banking Commands",
            value=(
                "`sim deposit <amount>` / `/deposit <amount>` - Deposit to bank\n"
                "`sim withdraw <amount>` / `/withdraw <amount>` - Withdraw from bank\n"
                "`sim loan <amount>` / `/loan <amount>` - Take out a loan\n"
                "`sim pay_loan` / `/pay_loan` - Pay back your loan"
            ),
            inline=False
        )

        # Games Commands
        embed.add_field(
            name="🎮 Games Commands",
            value=(
                "`sim blackjack <bet>` / `/blackjack <bet>` - Play blackjack\n"
                "`sim slots <bet>` / `/slots <bet>` - Play slot machine\n"
                "`sim lottery` / `/lottery` - Buy lottery ticket\n"
                "`sim coinflip <bet> <choice>` / `/coinflip <bet> <choice>` - Flip a coin"
            ),
            inline=False
        )

        # Social Commands
        embed.add_field(
            name="👥 Social Commands",
            value=(
                "`sim marry <user>` / `/marry <user>` - Propose marriage\n"
                "`sim divorce` / `/divorce` - End marriage\n"
                "`sim gift <user> <amount>` / `/gift <user> <amount>` - Gift money\n"
                "`sim reputation <user>` / `/reputation <user>` - Give reputation"
            ),
            inline=False
        )

        # Crime Commands
        embed.add_field(
            name="🚔 Crime Commands",
            value=(
                "`sim rob <user>` / `/rob <user>` - Rob another user\n"
                "`sim heist` / `/heist` - Attempt a bank heist\n"
                "`sim steal <user>` / `/steal <user>` - Steal from someone\n"
                "`sim jail_status` / `/jail_status` - Check if you're in jail"
            ),
            inline=False
        )

        embed.set_footer(text="Use 'sim help <command>' to get detailed info about a specific command!")
        return embed

    async def get_command_help(self, command_name):
        """Get help for a specific command"""
        command_help = {
            "start": {
                "description": "Start your SimCoin journey and create an account",
                "usage": "sim start",
                "aliases": []
            },
            "balance": {
                "description": "Check your or someone else's balance",
                "usage": "sim balance [user]",
                "aliases": ["bal", "money"]
            },
            "work": {
                "description": "Work to earn money (1 hour cooldown)",
                "usage": "sim work",
                "aliases": ["w"]
            },
            "mine": {
                "description": "Mine cryptocurrency (2 hour cooldown)",
                "usage": "sim mine",
                "aliases": ["m"]
            },
            "rob": {
                "description": "Rob another user (risk going to jail)",
                "usage": "sim rob <user>",
                "aliases": ["steal"]
            }
        }

        cmd_info = command_help.get(command_name.lower())
        if not cmd_info:
            embed = discord.Embed(
                title="❌ Command Not Found",
                description=f"No help available for command '{command_name}'",
                color=0xff0000
            )
            return embed

        embed = discord.Embed(
            title=f"📖 Help: {command_name}",
            description=cmd_info["description"],
            color=0x3498db
        )
        embed.add_field(
            name="Usage",
            value=f"`{cmd_info['usage']}`",
            inline=False
        )
        if cmd_info["aliases"]:
            embed.add_field(
                name="Aliases",
                value=", ".join([f"`{alias}`" for alias in cmd_info["aliases"]]),
                inline=False
            )

        return embed

    @commands.command(name="profile", aliases=['p'])
    async def profile_prefix(self, ctx, user: discord.Member = None):
        """Profile command (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        target_user = user or ctx.author
        user_id = str(target_user.id)
        user_data = self.data_manager.load_user_data(user_id)

        if not user_data:
            if target_user == ctx.author:
                embed = discord.Embed(
                    title="❌ No Profile Found",
                    description="You don't have a SimCoin account yet! Use `sim start` to create one.",
                    color=0xff0000
                )
            else:
                embed = discord.Embed(
                    title="❌ No Profile Found",
                    description=f"{target_user.mention} doesn't have a SimCoin account yet.",
                    color=0xff0000
                )
            await ctx.send(embed=embed)
            return

        # Calculate total wealth
        portfolio_value = 0
        if user_data.get('portfolio'):
            prices = self.data_manager.load_prices()
            for coin, amount in user_data['portfolio'].items():
                if coin in prices:
                    portfolio_value += amount * prices[coin].get('price', 0)

        total_wealth = user_data.get('balance', 0) + user_data.get('bank', 0) + portfolio_value

        embed = discord.Embed(
            title=f"👤 {target_user.display_name}'s Profile",
            color=0x3498db
        )
        embed.set_thumbnail(url=target_user.avatar.url if target_user.avatar else target_user.default_avatar.url)

        # Basic Info
        embed.add_field(
            name="💰 Wallet",
            value=f"${user_data.get('balance', 0):.2f}",
            inline=True
        )
        embed.add_field(
            name="🏦 Bank",
            value=f"${user_data.get('bank', 0):.2f}",
            inline=True
        )
        embed.add_field(
            name="💎 Portfolio",
            value=f"${portfolio_value:.2f}",
            inline=True
        )
        embed.add_field(
            name="💵 Total Wealth",
            value=f"${total_wealth:.2f}",
            inline=True
        )
        embed.add_field(
            name="📊 Level",
            value=f"{user_data.get('level', 1)}",
            inline=True
        )
        embed.add_field(
            name="⭐ XP",
            value=f"{user_data.get('xp', 0)}",
            inline=True
        )

        # Job Info
        job = user_data.get('job', 'Unemployed')
        embed.add_field(
            name="💼 Job",
            value=job,
            inline=True
        )

        # Reputation
        embed.add_field(
            name="🏆 Reputation",
            value=f"{user_data.get('reputation', 0)}",
            inline=True
        )

        # Marriage Status
        marriage = user_data.get('marriage')
        if marriage:
            try:
                partner = await self.bot.fetch_user(int(marriage))
                marriage_status = f"💍 {partner.mention}"
            except:
                marriage_status = "💍 Unknown User"
        else:
            marriage_status = "💔 Single"

        embed.add_field(
            name="👥 Relationship",
            value=marriage_status,
            inline=True
        )

        await ctx.send(embed=embed)

    @app_commands.command(name="profile", description="View user profile")
    async def profile_slash(self, interaction: discord.Interaction, user: discord.Member = None):
        """View user profile"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        target_user = user or interaction.user
        user_id = str(target_user.id)
        user_data = self.data_manager.load_user_data(user_id)

        if not user_data:
            if target_user == interaction.user:
                embed = discord.Embed(
                    title="❌ No Profile Found",
                    description="You don't have a SimCoin account yet! Use `/start` to create one.",
                    color=0xff0000
                )
            else:
                embed = discord.Embed(
                    title="❌ No Profile Found",
                    description=f"{target_user.mention} doesn't have a SimCoin account yet.",
                    color=0xff0000
                )
            await interaction.response.send_message(embed=embed)
            return

        # Calculate total wealth
        portfolio_value = 0
        if user_data.get('portfolio'):
            prices = self.data_manager.load_prices()
            for coin, amount in user_data['portfolio'].items():
                if coin in prices:
                    portfolio_value += amount * prices[coin].get('price', 0)

        total_wealth = user_data.get('balance', 0) + user_data.get('bank', 0) + portfolio_value

        embed = discord.Embed(
            title=f"👤 {target_user.display_name}'s Profile",
            color=0x3498db
        )
        embed.set_thumbnail(url=target_user.avatar.url if target_user.avatar else target_user.default_avatar.url)

        # Basic Info
        embed.add_field(
            name="💰 Wallet",
            value=f"${user_data.get('balance', 0):.2f}",
            inline=True
        )
        embed.add_field(
            name="🏦 Bank",
            value=f"${user_data.get('bank', 0):.2f}",
            inline=True
        )
        embed.add_field(
            name="💎 Portfolio",
            value=f"${portfolio_value:.2f}",
            inline=True
        )
        embed.add_field(
            name="💵 Total Wealth",
            value=f"${total_wealth:.2f}",
            inline=True
        )
        embed.add_field(
            name="📊 Level",
            value=f"{user_data.get('level', 1)}",
            inline=True
        )
        embed.add_field(
            name="⭐ XP",
            value=f"{user_data.get('xp', 0)}",
            inline=True
        )

        # Job Info
        job = user_data.get('job', 'Unemployed')
        embed.add_field(
            name="💼 Job",
            value=job,
            inline=True
        )

        # Reputation
        embed.add_field(
            name="🏆 Reputation",
            value=f"{user_data.get('reputation', 0)}",
            inline=True
        )

        # Marriage Status
        marriage = user_data.get('marriage')
        if marriage:
            try:
                partner = await self.bot.fetch_user(int(marriage))
                marriage_status = f"💍 {partner.mention}"
            except:
                marriage_status = "💍 Unknown User"
        else:
            marriage_status = "💔 Single"

        embed.add_field(
            name="👥 Relationship",
            value=marriage_status,
            inline=True
        )

        # Statistics
        created_at = user_data.get('created_at')
        if created_at:
            created_date = datetime.fromisoformat(created_at)
            days_active = (datetime.now() - created_date).days
            embed.add_field(
                name="📅 Member Since",
                value=f"{days_active} days ago",
                inline=True
            )

        embed.add_field(
            name="💸 Total Earned",
            value=f"${user_data.get('total_earned', 0):.2f}",
            inline=True
        )

        embed.add_field(
            name="🛒 Total Spent",
            value=f"${user_data.get('total_spent', 0):.2f}",
            inline=True
        )

        # Top cryptocurrencies
        if user_data.get('portfolio'):
            top_coins = sorted(
                user_data['portfolio'].items(),
                key=lambda x: x[1],
                reverse=True
            )[:3]

            if top_coins:
                coin_text = "\n".join([f"• {coin}: {amount:.4f}" for coin, amount in top_coins])
                embed.add_field(
                    name="🏅 Top Cryptocurrencies",
                    value=coin_text,
                    inline=False
                )

        await interaction.response.send_message(embed=embed)

    async def create_leaderboard_embed(self, current_user_id: str) -> discord.Embed:
        """Creates the leaderboard embed"""
        all_users = self.data_manager.get_all_users()

        if not all_users:
            embed = discord.Embed(
                title="📊 Leaderboard",
                description="No users found! Be the first to use `/start`",
                color=0x3498db
            )
            return embed

        # Calculate total wealth for each user
        prices = self.data_manager.load_prices()
        user_wealth = []

        for user_id, user_data in all_users.items():
            balance = user_data.get('balance', 0)
            bank = user_data.get('bank', 0)

            # Calculate portfolio value
            portfolio_value = 0
            portfolio = user_data.get('portfolio', {})
            for coin, amount in portfolio.items():
                if coin in prices:
                    portfolio_value += amount * prices[coin].get('price', 0)

            total_wealth = balance + bank + portfolio_value
            user_wealth.append((user_id, total_wealth, user_data))

        # Sort by wealth
        user_wealth.sort(key=lambda x: x[1], reverse=True)

        embed = discord.Embed(
            title="🏆 SimCoin Leaderboard",
            description="Top users by total wealth (wallet + bank + portfolio)",
            color=0xffd700
        )

        # Top 10 users
        for i, (user_id, wealth, user_data) in enumerate(user_wealth[:10]):
            try:
                user = await self.bot.fetch_user(int(user_id))
                username = user.display_name
            except:
                username = f"User {user_id[:8]}..."

            # Medal for top 3
            if i == 0:
                medal = "🥇"
            elif i == 1:
                medal = "🥈"
            elif i == 2:
                medal = "🥉"
            else:
                medal = f"{i+1}."

            level = user_data.get('level', 1)
            embed.add_field(
                name=f"{medal} {username}",
                value=f"💰 ${wealth:.2f}\n📊 Level {level}",
                inline=True
            )

        # Add user's position if not in top 10
        user_position = None

        for i, (user_id, wealth, user_data) in enumerate(user_wealth):
            if user_id == current_user_id:
                user_position = i + 1
                break

        if user_position and user_position > 10:
            embed.add_field(
                name="📍 Your Position",
                value=f"Rank #{user_position}",
                inline=False
            )

        embed.set_footer(text=f"Total users: {len(all_users)}")
        return embed


    @commands.command(name="daily")
    async def daily_prefix(self, ctx):
        """Daily command (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        user_id = str(ctx.author.id)
        user_data = self.data_manager.load_user_data(user_id)

        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `sim start` to create one.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        # Check daily cooldown
        last_daily = user_data.get('last_daily')
        if last_daily:
            last_daily_time = datetime.fromisoformat(last_daily)
            time_since_daily = datetime.now() - last_daily_time

            if time_since_daily < timedelta(hours=20):
                remaining = timedelta(hours=20) - time_since_daily
                hours = remaining.seconds // 3600
                minutes = (remaining.seconds % 3600) // 60

                embed = discord.Embed(
                    title="⏰ Daily Bonus on Cooldown",
                    description=f"You can claim your daily bonus in {hours}h {minutes}m",
                    color=0xff9900
                )
                await ctx.send(embed=embed)
                return

        # Calculate daily bonus
        base_bonus = 200
        level_bonus = user_data.get('level', 1) * 10
        total_bonus = base_bonus + level_bonus

        # Update user data
        user_data['balance'] = user_data.get('balance', 0) + total_bonus
        user_data['total_earned'] = user_data.get('total_earned', 0) + total_bonus
        user_data['last_daily'] = datetime.now().isoformat()
        user_data['xp'] = user_data.get('xp', 0) + 25

        self.data_manager.save_user_data(user_id, user_data)

        embed = discord.Embed(
            title="🎁 Daily Bonus Claimed!",
            description=f"You received your daily bonus!",
            color=0x00ff00
        )
        embed.add_field(
            name="💰 Bonus Amount",
            value=f"${total_bonus:.2f}",
            inline=True
        )
        embed.add_field(
            name="⭐ XP Gained",
            value="25 XP",
            inline=True
        )
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )

        await ctx.send(embed=embed)

    @app_commands.command(name="daily", description="Claim your daily bonus")
    async def daily_slash(self, interaction: discord.Interaction):
        """Daily bonus command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_id = str(interaction.user.id)
        user_data = self.data_manager.load_user_data(user_id)

        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        # Check daily cooldown
        last_daily = user_data.get('last_daily')
        if last_daily:
            last_daily_time = datetime.fromisoformat(last_daily)
            time_since_daily = datetime.now() - last_daily_time

            if time_since_daily < timedelta(hours=20):  # 20 hour cooldown
                remaining = timedelta(hours=20) - time_since_daily
                hours = remaining.seconds // 3600
                minutes = (remaining.seconds % 3600) // 60

                embed = discord.Embed(
                    title="⏰ Daily Bonus on Cooldown",
                    description=f"You can claim your daily bonus in {hours}h {minutes}m",
                    color=0xff9900
                )
                await interaction.response.send_message(embed=embed)
                return

        # Calculate daily bonus
        base_bonus = 200
        level_bonus = user_data.get('level', 1) * 10
        streak_bonus = 0  # Could implement streak system later

        total_bonus = base_bonus + level_bonus + streak_bonus

        # Apply seasonal bonus if applicable
        if hasattr(self.bot, 'seasonal_manager'):
            seasonal_multiplier = self.bot.seasonal_manager.get_seasonal_bonus('daily')
            total_bonus *= seasonal_multiplier

        # Update user data
        user_data['balance'] = user_data.get('balance', 0) + total_bonus
        user_data['total_earned'] = user_data.get('total_earned', 0) + total_bonus
        user_data['last_daily'] = datetime.now().isoformat()
        user_data['xp'] = user_data.get('xp', 0) + 25

        self.data_manager.save_user_data(user_id, user_data)

        embed = discord.Embed(
            title="🎁 Daily Bonus Claimed!",
            description=f"You received your daily bonus!",
            color=0x00ff00
        )
        embed.add_field(
            name="💰 Bonus Amount",
            value=f"${total_bonus:.2f}",
            inline=True
        )
        embed.add_field(
            name="⭐ XP Gained",
            value="25 XP",
            inline=True
        )
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        embed.add_field(
            name="🔄 Next Daily",
            value="Available in 20 hours",
            inline=False
        )

        await interaction.response.send_message(embed=embed)

    @commands.command(name="leaderboard", aliases=['lb', 'top'])
    async def leaderboard_prefix(self, ctx):
        """Leaderboard command (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        embed = await self.create_leaderboard_embed(str(ctx.author.id))
        await ctx.send(embed=embed)

    @app_commands.command(name="leaderboard", description="View the top SimCoin users")
    async def leaderboard_slash(self, interaction: discord.Interaction):
        """Display leaderboard"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = await self.create_leaderboard_embed(str(interaction.user.id))
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(CoreCommands(bot))
import discord
from discord.ext import commands
from discord import app_commands
import json
import os
import random
from datetime import datetime, timedelta
from utils.data_manager import DataManager
from utils.cooldowns import CooldownManager

class EconomyCommands(commands.Cog):
    """Economy and work-related commands"""

    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
        self.cooldown_manager = CooldownManager()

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

    async def create_balance_embed(self, target_user):
        """Helper function to create the balance embed"""
        user_id = str(target_user.id)
        user_data = self.data_manager.load_user_data(user_id)

        if not user_data:
            if target_user == interaction.user: # This line should refer to the context of the call, not a global interaction
                embed = discord.Embed(
                    title="❌ No Account Found",
                    description="You don't have a SimCoin account yet! Use `/start` or `sim start` to create one.",
                    color=0xff0000
                )
            else:
                embed = discord.Embed(
                    title="❌ No Account Found",
                    description=f"{target_user.mention} doesn't have a SimCoin account yet.",
                    color=0xff0000
                )
            return embed

        # Calculate portfolio value
        portfolio_value = 0
        if user_data.get('portfolio'):
            prices = self.data_manager.load_prices()
            for coin, amount in user_data['portfolio'].items():
                if coin in prices:
                    portfolio_value += amount * prices[coin].get('price', 0)

        total_wealth = user_data.get('balance', 0) + user_data.get('bank', 0) + portfolio_value

        embed = discord.Embed(
            title=f"💰 {target_user.display_name}'s Balance",
            color=0x3498db
        )
        embed.set_thumbnail(url=target_user.avatar.url if target_user.avatar else target_user.default_avatar.url)

        embed.add_field(
            name="💳 Wallet",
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
            inline=False
        )
        return embed

    @commands.command(name="balance", aliases=['bal', 'money'])
    async def balance_prefix(self, ctx, user: discord.Member = None):
        """Check balance (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        target_user = user or ctx.author
        embed = await self.create_balance_embed(target_user)
        await ctx.send(embed=embed)

    @app_commands.command(name="balance", description="Check your or someone else's balance")
    async def balance_slash(self, interaction: discord.Interaction, user: discord.Member = None):
        """Check balance command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        target_user = user or interaction.user
        embed = await self.create_balance_embed(target_user) # Reusing the helper function
        await interaction.response.send_message(embed=embed)


    async def process_work(self, user_id):
        """Helper function to process the work logic"""
        user_data = self.data_manager.load_user_data(user_id)

        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` or `sim start` to create one.",
                color=0xff0000
            )
            return embed

        # Check work cooldown
        last_work = user_data.get('last_work')
        if last_work:
            last_work_time = datetime.fromisoformat(last_work)
            time_since_work = datetime.now() - last_work_time

            if time_since_work < timedelta(hours=1):
                remaining = timedelta(hours=1) - time_since_work
                minutes = remaining.seconds // 60

                embed = discord.Embed(
                    title="⏰ Work Cooldown",
                    description=f"You need to rest! Try again in {minutes} minutes.",
                    color=0xff9900
                )
                return embed

        # Calculate earnings
        base_earnings = 50
        level_bonus = user_data.get('level', 1) * 5
        job_bonus = 0

        # Job bonus
        job = user_data.get('job')
        job_multipliers = {
            'cashier': 1.2,
            'waiter': 1.3,
            'driver': 1.4,
            'manager': 1.6,
            'engineer': 1.8,
            'doctor': 2.0,
            'lawyer': 2.2,
            'ceo': 2.5
        }

        if job and job.lower() in job_multipliers:
            job_bonus = base_earnings * (job_multipliers[job.lower()] - 1)

        # Random variation
        variation = random.uniform(0.8, 1.3)
        total_earnings = (base_earnings + level_bonus + job_bonus) * variation

        # Global event bonuses
        if hasattr(self.bot, 'event_manager') and self.bot.event_manager:
            event_multiplier = self.bot.event_manager.get_work_multiplier()
            total_earnings *= event_multiplier

        # Seasonal bonuses
        if hasattr(self.bot, 'seasonal_manager'):
            seasonal_multiplier = self.bot.seasonal_manager.get_seasonal_bonus('work')
            total_earnings *= seasonal_multiplier

        # Experience gained
        xp_gained = random.randint(8, 15)

        # Update user data
        user_data['balance'] = user_data.get('balance', 0) + total_earnings
        user_data['total_earned'] = user_data.get('total_earned', 0) + total_earnings
        user_data['xp'] = user_data.get('xp', 0) + xp_gained
        user_data['last_work'] = datetime.now().isoformat()

        # Level up check
        old_level = user_data.get('level', 1)
        new_level = (user_data['xp'] // 100) + 1
        user_data['level'] = new_level

        self.data_manager.save_user_data(user_id, user_data)

        # Work scenarios
        work_scenarios = [
            ("📝 Office Work", "You completed paperwork and handled client calls."),
            ("🏪 Retail", "You helped customers and managed the cash register."),
            ("🚗 Delivery", "You delivered packages around the city."),
            ("🍽️ Restaurant", "You served customers and cleaned tables."),
            ("🔧 Maintenance", "You fixed equipment and cleaned facilities."),
            ("💻 Programming", "You wrote code and debugged software."),
            ("📱 Customer Service", "You resolved customer issues via phone."),
            ("🏗️ Construction", "You worked on a building project."),
            ("🩺 Healthcare", "You assisted patients and maintained records."),
            ("🎓 Teaching", "You taught classes and graded assignments.")
        ]

        if job:
            scenario_title = f"💼 {job.title()} Work"
            scenario_desc = f"You worked as a {job} and did an excellent job!"
        else:
            scenario_title, scenario_desc = random.choice(work_scenarios)

        embed = discord.Embed(
            title=scenario_title,
            description=scenario_desc,
            color=0x00ff00
        )
        embed.add_field(
            name="💰 Earnings",
            value=f"${total_earnings:.2f}",
            inline=True
        )
        embed.add_field(
            name="⭐ XP Gained",
            value=f"{xp_gained} XP",
            inline=True
        )
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )

        # Level up notification
        if new_level > old_level:
            embed.add_field(
                name="🎉 Level Up!",
                value=f"You reached level {new_level}!",
                inline=False
            )

        embed.set_footer(text="Come back in 1 hour to work again!")
        return embed

    @commands.command(name="work", aliases=['w'])
    async def work_prefix(self, ctx):
        """Work command (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        embed = await self.process_work(str(ctx.author.id))
        await ctx.send(embed=embed)

    @app_commands.command(name="work", description="Work to earn money")
    async def work_slash(self, interaction: discord.Interaction):
        """Work command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = await self.process_work(str(interaction.user.id)) # Reusing the helper function
        await interaction.response.send_message(embed=embed)

    async def process_mine(self, user_id):
        """Helper function to process the mining logic"""
        user_data = self.data_manager.load_user_data(user_id)

        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` or `sim start` to create one.",
                color=0xff0000
            )
            return embed

        # Check mining cooldown
        last_mine = user_data.get('last_mine')
        if last_mine:
            last_mine_time = datetime.fromisoformat(last_mine)
            time_since_mine = datetime.now() - last_mine_time

            if time_since_mine < timedelta(hours=2):
                remaining = timedelta(hours=2) - time_since_mine
                hours = remaining.seconds // 3600
                minutes = (remaining.seconds % 3600) // 60

                embed = discord.Embed(
                    title="⏰ Mining Cooldown",
                    description=f"Your mining equipment is cooling down! Try again in {hours}h {minutes}m.",
                    color=0xff9900
                )
                return embed

        # Mining simulation
        prices = self.data_manager.load_prices()
        available_coins = list(prices.keys())

        # Mining success rate and amounts based on level
        level = user_data.get('level', 1)
        success_rate = min(0.7 + (level * 0.02), 0.95)  # Max 95% success rate

        if random.random() > success_rate:
            # Mining failed
            embed = discord.Embed(
                title="⛏️ Mining Failed",
                description="Your mining attempt was unsuccessful. The equipment malfunctioned or you hit a dead end.",
                color=0xff4444
            )
            embed.add_field(
                name="⭐ XP Gained",
                value="5 XP (for the effort)",
                inline=True
            )

            user_data['xp'] = user_data.get('xp', 0) + 5
            user_data['last_mine'] = datetime.now().isoformat()
            self.data_manager.save_user_data(user_id, user_data)

            embed.set_footer(text="Better luck next time! Try again in 2 hours.")
            return embed

        # Successful mining
        mined_coin = random.choice(available_coins)

        # Amount based on coin price (more expensive coins = less amount)
        coin_price = prices[mined_coin].get('price', 1)
        base_amount = 100 / coin_price  # Inverse relationship with price
        level_multiplier = 1 + (level * 0.1)
        random_multiplier = random.uniform(0.5, 2.0)

        mined_amount = base_amount * level_multiplier * random_multiplier * 0.01

        # Global event bonuses
        if hasattr(self.bot, 'event_manager') and self.bot.event_manager:
            event_multiplier = self.bot.event_manager.get_mining_multiplier()
            mined_amount *= event_multiplier

        # Seasonal bonuses
        if hasattr(self.bot, 'seasonal_manager'):
            seasonal_multiplier = self.bot.seasonal_manager.get_seasonal_bonus('mining')
            mined_amount *= seasonal_multiplier

        # XP gained
        xp_gained = random.randint(10, 20)

        # Update portfolio
        portfolio = user_data.get('portfolio', {})
        portfolio[mined_coin] = portfolio.get(mined_coin, 0) + mined_amount
        user_data['portfolio'] = portfolio
        user_data['xp'] = user_data.get('xp', 0) + xp_gained
        user_data['last_mine'] = datetime.now().isoformat()

        # Level up check
        old_level = user_data.get('level', 1)
        new_level = (user_data['xp'] // 100) + 1
        user_data['level'] = new_level

        self.data_manager.save_user_data(user_id, user_data)

        # Calculate value
        mined_value = mined_amount * coin_price

        embed = discord.Embed(
            title="⛏️ Mining Successful!",
            description=f"Your mining equipment struck gold! You found some {mined_coin}.",
            color=0x00ff00
        )
        embed.add_field(
            name="💎 Mined",
            value=f"{mined_amount:.6f} {mined_coin}",
            inline=True
        )
        embed.add_field(
            name="💰 Value",
            value=f"${mined_value:.2f}",
            inline=True
        )
        embed.add_field(
            name="⭐ XP Gained",
            value=f"{xp_gained} XP",
            inline=True
        )

        # Level up notification
        if new_level > old_level:
            embed.add_field(
                name="🎉 Level Up!",
                value=f"You reached level {new_level}! Mining efficiency increased.",
                inline=False
            )

        embed.set_footer(text="Your mining equipment needs 2 hours to cool down.")
        return embed

    @commands.command(name="mine", aliases=['m'])
    async def mine_prefix(self, ctx):
        """Mine command (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        embed = await self.process_mine(str(ctx.author.id))
        await ctx.send(embed=embed)

    @app_commands.command(name="mine", description="Mine cryptocurrency")
    async def mine_slash(self, interaction: discord.Interaction):
        """Mining command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = await self.process_mine(str(interaction.user.id)) # Reusing the helper function
        await interaction.response.send_message(embed=embed)

    @commands.command(name="shop", aliases=['store'])
    async def shop_prefix(self, ctx):
        """Shop command (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        # Load shop items
        try:
            with open('data/shop_items.json', 'r') as f:
                shop_items = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            # Create default shop if not exists
            shop_items = {
                "tools": {
                    "name": "Mining Tools",
                    "price": 500,
                    "description": "Improve your mining efficiency by 10%",
                    "emoji": "⛏️",
                    "type": "tool"
                },
                "laptop": {
                    "name": "Gaming Laptop",
                    "price": 2000,
                    "description": "A high-end laptop for better work productivity",
                    "emoji": "💻",
                    "type": "electronics"
                },
                "car": {
                    "name": "Sports Car",
                    "price": 25000,
                    "description": "A flashy sports car to show off your wealth",
                    "emoji": "🏎️",
                    "type": "vehicle"
                },
                "house": {
                    "name": "Luxury House",
                    "price": 100000,
                    "description": "A beautiful mansion with all amenities",
                    "emoji": "🏰",
                    "type": "property"
                },
                "coffee": {
                    "name": "Premium Coffee",
                    "price": 50,
                    "description": "Boost your energy for work (+25% next work earnings)",
                    "emoji": "☕",
                    "type": "consumable"
                }
            }

            # Save default shop
            os.makedirs('data', exist_ok=True)
            with open('data/shop_items.json', 'w') as f:
                json.dump(shop_items, f, indent=2)

        embed = discord.Embed(
            title="🏪 SimCoin Shop",
            description="Welcome to the SimCoin shop! Buy items to enhance your experience.",
            color=0x3498db
        )

        # Group items by type
        item_types = {}
        for item_id, item_data in shop_items.items():
            item_type = item_data.get('type', 'misc')
            if item_type not in item_types:
                item_types[item_type] = []
            item_types[item_type].append((item_id, item_data))

        # Display items by type
        for item_type, items in item_types.items():
            type_name = item_type.title()
            type_text = ""

            for item_id, item_data in items:
                emoji = item_data.get('emoji', '📦')
                name = item_data.get('name', item_id)
                price = item_data.get('price', 0)
                type_text += f"{emoji} **{name}** - ${price:,}\n"

            if type_text:
                embed.add_field(
                    name=f"🏷️ {type_name}",
                    value=type_text.strip(),
                    inline=False
                )

        embed.add_field(
            name="💡 How to Buy",
            value="Use `sim buy <item_name>` to purchase items!\nExample: `sim buy coffee`",
            inline=False
        )

        embed.set_footer(text="Visit 'sim inventory' to see your items!")
        await ctx.send(embed=embed)

    @app_commands.command(name="shop", description="Browse the SimCoin shop")
    async def shop_slash(self, interaction: discord.Interaction):
        """Shop command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        # Load shop items
        try:
            with open('data/shop_items.json', 'r') as f:
                shop_items = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            # Create default shop if not exists
            shop_items = {
                "tools": {
                    "name": "Mining Tools",
                    "price": 500,
                    "description": "Improve your mining efficiency by 10%",
                    "emoji": "⛏️",
                    "type": "tool"
                },
                "laptop": {
                    "name": "Gaming Laptop",
                    "price": 2000,
                    "description": "A high-end laptop for better work productivity",
                    "emoji": "💻",
                    "type": "electronics"
                },
                "car": {
                    "name": "Sports Car",
                    "price": 25000,
                    "description": "A flashy sports car to show off your wealth",
                    "emoji": "🏎️",
                    "type": "vehicle"
                },
                "house": {
                    "name": "Luxury House",
                    "price": 100000,
                    "description": "A beautiful mansion with all amenities",
                    "emoji": "🏰",
                    "type": "property"
                },
                "coffee": {
                    "name": "Premium Coffee",
                    "price": 50,
                    "description": "Boost your energy for work (+25% next work earnings)",
                    "emoji": "☕",
                    "type": "consumable"
                },
                "energy_drink": {
                    "name": "Energy Drink",
                    "price": 75,
                    "description": "Reduce work cooldown by 30 minutes",
                    "emoji": "⚡",
                    "type": "consumable"
                }
            }

            # Save default shop
            os.makedirs('data', exist_ok=True)
            with open('data/shop_items.json', 'w') as f:
                json.dump(shop_items, f, indent=2)

        embed = discord.Embed(
            title="🏪 SimCoin Shop",
            description="Welcome to the SimCoin shop! Buy items to enhance your experience.",
            color=0x3498db
        )

        # Group items by type
        item_types = {}
        for item_id, item_data in shop_items.items():
            item_type = item_data.get('type', 'misc')
            if item_type not in item_types:
                item_types[item_type] = []
            item_types[item_type].append((item_id, item_data))

        # Display items by type
        for item_type, items in item_types.items():
            type_name = item_type.title()
            type_text = ""

            for item_id, item_data in items:
                emoji = item_data.get('emoji', '📦')
                name = item_data.get('name', item_id)
                price = item_data.get('price', 0)
                type_text += f"{emoji} **{name}** - ${price:,}\n"

            if type_text:
                embed.add_field(
                    name=f"🏷️ {type_name}",
                    value=type_text.strip(),
                    inline=False
                )

        embed.add_field(
            name="💡 How to Buy",
            value="Use `/buy <item_name>` to purchase items or `sim buy <item_name>`!\nExample: `/buy coffee` or `sim buy coffee`",
            inline=False
        )

        embed.set_footer(text="Visit /inventory or sim inventory to see your items!")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="buy", description="Buy an item from the shop")
    async def buy_slash(self, interaction: discord.Interaction, item: str):
        """Buy item command"""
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
                description="You need a SimCoin account first! Use `/start` or `sim start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        # Load shop items
        try:
            with open('data/shop_items.json', 'r') as f:
                shop_items = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            embed = discord.Embed(
                title="❌ Shop Unavailable",
                description="The shop is currently unavailable. Please try again later.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        # Find item (case insensitive)
        item_id = None
        item_data = None

        for shop_item_id, shop_item_data in shop_items.items():
            if (shop_item_id.lower() == item.lower() or
                shop_item_data.get('name', '').lower() == item.lower()):
                item_id = shop_item_id
                item_data = shop_item_data
                break

        if not item_data:
            embed = discord.Embed(
                title="❌ Item Not Found",
                description=f"'{item}' is not available in the shop. Use `/shop` or `sim shop` to see available items.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        # Check if user can afford it
        price = item_data.get('price', 0)
        if user_data.get('balance', 0) < price:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${price:,} to buy {item_data.get('name', item)}, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        # Process purchase
        user_data['balance'] -= price
        user_data['total_spent'] = user_data.get('total_spent', 0) + price

        # Add to inventory
        inventory = user_data.get('inventory', {})
        inventory[item_id] = inventory.get(item_id, 0) + 1
        user_data['inventory'] = inventory

        self.data_manager.save_user_data(user_id, user_data)

        embed = discord.Embed(
            title="✅ Purchase Successful!",
            description=f"You bought {item_data.get('emoji', '📦')} **{item_data.get('name', item)}**!",
            color=0x00ff00
        )
        embed.add_field(
            name="💰 Price",
            value=f"${price:,}",
            inline=True
        )
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        embed.add_field(
            name="📋 Description",
            value=item_data.get('description', 'No description available.'),
            inline=False
        )

        await interaction.response.send_message(embed=embed)

    @commands.command(name="buy", aliases=['b'])
    async def buy_prefix(self, ctx, *, item: str):
        """Buy item command (prefix version)"""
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
                description="You need a SimCoin account first! Use `/start` or `sim start` to create one.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        # Load shop items
        try:
            with open('data/shop_items.json', 'r') as f:
                shop_items = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            embed = discord.Embed(
                title="❌ Shop Unavailable",
                description="The shop is currently unavailable. Please try again later.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        # Find item (case insensitive)
        item_id = None
        item_data = None

        for shop_item_id, shop_item_data in shop_items.items():
            if (shop_item_id.lower() == item.lower() or
                shop_item_data.get('name', '').lower() == item.lower()):
                item_id = shop_item_id
                item_data = shop_item_data
                break

        if not item_data:
            embed = discord.Embed(
                title="❌ Item Not Found",
                description=f"'{item}' is not available in the shop. Use `/shop` or `sim shop` to see available items.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        # Check if user can afford it
        price = item_data.get('price', 0)
        if user_data.get('balance', 0) < price:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${price:,} to buy {item_data.get('name', item)}, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        # Process purchase
        user_data['balance'] -= price
        user_data['total_spent'] = user_data.get('total_spent', 0) + price

        # Add to inventory
        inventory = user_data.get('inventory', {})
        inventory[item_id] = inventory.get(item_id, 0) + 1
        user_data['inventory'] = inventory

        self.data_manager.save_user_data(user_id, user_data)

        embed = discord.Embed(
            title="✅ Purchase Successful!",
            description=f"You bought {item_data.get('emoji', '📦')} **{item_data.get('name', item)}**!",
            color=0x00ff00
        )
        embed.add_field(
            name="💰 Price",
            value=f"${price:,}",
            inline=True
        )
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        embed.add_field(
            name="📋 Description",
            value=item_data.get('description', 'No description available.'),
            inline=False
        )

        await ctx.send(embed=embed)

    @app_commands.command(name="inventory", description="View your inventory")
    async def inventory_slash(self, interaction: discord.Interaction):
        """Inventory command"""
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
                description="You need a SimCoin account first! Use `/start` or `sim start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        inventory = user_data.get('inventory', {})

        if not inventory:
            embed = discord.Embed(
                title="🎒 Your Inventory",
                description="Your inventory is empty! Visit `/shop` or `sim shop` to buy items.",
                color=0x3498db
            )
            await interaction.response.send_message(embed=embed)
            return

        # Load shop items for item details
        try:
            with open('data/shop_items.json', 'r') as f:
                shop_items = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            shop_items = {}

        embed = discord.Embed(
            title="🎒 Your Inventory",
            description="Here are all the items you own:",
            color=0x3498db
        )

        total_value = 0

        for item_id, quantity in inventory.items():
            item_data = shop_items.get(item_id, {})
            emoji = item_data.get('emoji', '📦')
            name = item_data.get('name', item_id.title())
            price = item_data.get('price', 0)
            description = item_data.get('description', 'No description available.')

            total_value += price * quantity

            embed.add_field(
                name=f"{emoji} {name}",
                value=f"Quantity: {quantity}\nValue: ${price * quantity:,}\n*{description}*",
                inline=True
            )

        embed.add_field(
            name="💰 Total Inventory Value",
            value=f"${total_value:,}",
            inline=False
        )

        embed.set_footer(text="Items may provide passive bonuses or can be used in future features!")
        await interaction.response.send_message(embed=embed)

    @commands.command(name="inventory", aliases=['inv'])
    async def inventory_prefix(self, ctx):
        """Inventory command (prefix version)"""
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
                description="You need a SimCoin account first! Use `/start` or `sim start` to create one.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        inventory = user_data.get('inventory', {})

        if not inventory:
            embed = discord.Embed(
                title="🎒 Your Inventory",
                description="Your inventory is empty! Visit `/shop` or `sim shop` to buy items.",
                color=0x3498db
            )
            await ctx.send(embed=embed)
            return

        # Load shop items for item details
        try:
            with open('data/shop_items.json', 'r') as f:
                shop_items = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            shop_items = {}

        embed = discord.Embed(
            title="🎒 Your Inventory",
            description="Here are all the items you own:",
            color=0x3498db
        )

        total_value = 0

        for item_id, quantity in inventory.items():
            item_data = shop_items.get(item_id, {})
            emoji = item_data.get('emoji', '📦')
            name = item_data.get('name', item_id.title())
            price = item_data.get('price', 0)
            description = item_data.get('description', 'No description available.')

            total_value += price * quantity

            embed.add_field(
                name=f"{emoji} {name}",
                value=f"Quantity: {quantity}\nValue: ${price * quantity:,}\n*{description}*",
                inline=True
            )

        embed.add_field(
            name="💰 Total Inventory Value",
            value=f"${total_value:,}",
            inline=False
        )

        embed.set_footer(text="Items may provide passive bonuses or can be used in future features!")
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(EconomyCommands(bot))
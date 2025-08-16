import discord
from discord.ext import commands
from discord import app_commands
import json
import random
from datetime import datetime, timedelta
from utils.data_manager import DataManager

class PropertyCommands(commands.Cog):
    """Property buying, selling, and management commands"""
    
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
    
    def load_properties(self):
        """Load available properties"""
        try:
            with open('data/properties.json', 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            # Create default properties
            default_properties = {
                "apartment": {
                    "name": "Small Apartment",
                    "price": 50000,
                    "monthly_income": 500,
                    "description": "A cozy one-bedroom apartment in the city",
                    "emoji": "🏠",
                    "type": "residential"
                },
                "house": {
                    "name": "Family House",
                    "price": 150000,
                    "monthly_income": 1200,
                    "description": "A spacious family home with a garden",
                    "emoji": "🏡",
                    "type": "residential"
                },
                "mansion": {
                    "name": "Luxury Mansion",
                    "price": 500000,
                    "monthly_income": 3500,
                    "description": "An opulent mansion with premium amenities",
                    "emoji": "🏰",
                    "type": "residential"
                },
                "shop": {
                    "name": "Retail Shop",
                    "price": 100000,
                    "monthly_income": 800,
                    "description": "A commercial retail space downtown",
                    "emoji": "🏪",
                    "type": "commercial"
                },
                "office": {
                    "name": "Office Building",
                    "price": 750000,
                    "monthly_income": 5000,
                    "description": "A modern office building in the business district",
                    "emoji": "🏢",
                    "type": "commercial"
                },
                "warehouse": {
                    "name": "Industrial Warehouse",
                    "price": 200000,
                    "monthly_income": 1500,
                    "description": "A large warehouse for storage and distribution",
                    "emoji": "🏭",
                    "type": "industrial"
                }
            }
            
            # Save default properties
            import os
            os.makedirs('data', exist_ok=True)
            with open('data/properties.json', 'w') as f:
                json.dump(default_properties, f, indent=2)
            
            return default_properties
    
    @app_commands.command(name="properties", description="View available properties for purchase")
    async def properties_slash(self, interaction: discord.Interaction):
        """View available properties"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        properties = self.load_properties()
        
        embed = discord.Embed(
            title="🏘️ Real Estate Market",
            description="Available properties for investment",
            color=0x3498db
        )
        
        # Group properties by type
        property_types = {}
        for prop_id, prop_data in properties.items():
            prop_type = prop_data.get('type', 'misc')
            if prop_type not in property_types:
                property_types[prop_type] = []
            property_types[prop_type].append((prop_id, prop_data))
        
        for prop_type, props in property_types.items():
            type_text = ""
            for prop_id, prop_data in props:
                emoji = prop_data.get('emoji', '🏠')
                name = prop_data.get('name', prop_id)
                price = prop_data.get('price', 0)
                income = prop_data.get('monthly_income', 0)
                roi = (income * 12 / price * 100) if price > 0 else 0
                
                type_text += f"{emoji} **{name}**\n"
                type_text += f"💰 ${price:,} | 📈 ${income:,}/month | 📊 {roi:.1f}% ROI\n\n"
            
            embed.add_field(
                name=f"🏷️ {prop_type.title()} Properties",
                value=type_text.strip(),
                inline=False
            )
        
        embed.add_field(
            name="💡 How to Buy",
            value="Use `/buy_property <property_name>` to purchase!\nExample: `/buy_property apartment`",
            inline=False
        )
        
        embed.set_footer(text="Properties generate passive income every 24 hours!")
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="buy_property", description="Buy a property")
    async def buy_property_slash(self, interaction: discord.Interaction, property_name: str):
        """Buy property command"""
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
        
        properties = self.load_properties()
        
        # Find property (case insensitive)
        prop_id = None
        prop_data = None
        
        for pid, pdata in properties.items():
            if (pid.lower() == property_name.lower() or 
                pdata.get('name', '').lower() == property_name.lower()):
                prop_id = pid
                prop_data = pdata
                break
        
        if not prop_data:
            embed = discord.Embed(
                title="❌ Property Not Found",
                description=f"'{property_name}' is not available. Use `/properties` to see available options.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Check if user already owns this property
        user_properties = user_data.get('properties', [])
        if any(p.get('id') == prop_id for p in user_properties):
            embed = discord.Embed(
                title="❌ Already Owned",
                description=f"You already own a {prop_data.get('name', property_name)}!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        price = prop_data.get('price', 0)
        
        # Check if user can afford it
        if user_data.get('balance', 0) < price:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${price:,} to buy {prop_data.get('name', property_name)}, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Process purchase
        user_data['balance'] -= price
        user_data['total_spent'] = user_data.get('total_spent', 0) + price
        
        # Add property to user's portfolio
        new_property = {
            "id": prop_id,
            "name": prop_data.get('name', property_name),
            "purchase_price": price,
            "purchase_date": datetime.now().isoformat(),
            "last_income": None,
            "total_income": 0
        }
        
        if 'properties' not in user_data:
            user_data['properties'] = []
        user_data['properties'].append(new_property)
        
        self.data_manager.save_user_data(user_id, user_data)
        
        monthly_income = prop_data.get('monthly_income', 0)
        roi = (monthly_income * 12 / price * 100) if price > 0 else 0
        
        embed = discord.Embed(
            title="🎉 Property Purchased!",
            description=f"Congratulations! You bought {prop_data.get('emoji', '🏠')} **{prop_data.get('name', property_name)}**!",
            color=0x00ff00
        )
        embed.add_field(
            name="💰 Purchase Price",
            value=f"${price:,}",
            inline=True
        )
        embed.add_field(
            name="📈 Monthly Income",
            value=f"${monthly_income:,}",
            inline=True
        )
        embed.add_field(
            name="📊 Annual ROI",
            value=f"{roi:.1f}%",
            inline=True
        )
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        embed.add_field(
            name="🏘️ Total Properties",
            value=f"{len(user_data['properties'])}",
            inline=True
        )
        embed.add_field(
            name="📋 Description",
            value=prop_data.get('description', 'No description available.'),
            inline=False
        )
        
        embed.set_footer(text="Use /my_properties to manage your real estate portfolio!")
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="my_properties", description="View your property portfolio")
    async def my_properties_slash(self, interaction: discord.Interaction):
        """View user's properties"""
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
        
        user_properties = user_data.get('properties', [])
        
        if not user_properties:
            embed = discord.Embed(
                title="🏘️ Your Properties",
                description="You don't own any properties yet! Use `/properties` to see available options.",
                color=0x3498db
            )
            await interaction.response.send_message(embed=embed)
            return
        
        properties_data = self.load_properties()
        
        embed = discord.Embed(
            title="🏘️ Your Real Estate Portfolio",
            description="Your property investments and their performance",
            color=0x3498db
        )
        
        total_value = 0
        total_monthly_income = 0
        total_earned = 0
        
        for prop in user_properties:
            prop_id = prop.get('id')
            prop_info = properties_data.get(prop_id, {})
            
            purchase_price = prop.get('purchase_price', 0)
            monthly_income = prop_info.get('monthly_income', 0)
            total_income = prop.get('total_income', 0)
            
            # Calculate current value (could appreciate over time)
            current_value = purchase_price * random.uniform(0.9, 1.2)  # Simple appreciation model
            
            total_value += current_value
            total_monthly_income += monthly_income
            total_earned += total_income
            
            # Calculate days owned
            purchase_date = datetime.fromisoformat(prop.get('purchase_date', datetime.now().isoformat()))
            days_owned = (datetime.now() - purchase_date).days
            
            embed.add_field(
                name=f"{prop_info.get('emoji', '🏠')} {prop.get('name', prop_id)}",
                value=(
                    f"💰 Purchase: ${purchase_price:,}\n"
                    f"📈 Current Value: ${current_value:,.0f}\n"
                    f"💵 Monthly Income: ${monthly_income:,}\n"
                    f"📊 Total Earned: ${total_income:,.0f}\n"
                    f"📅 Owned: {days_owned} days"
                ),
                inline=True
            )
        
        # Portfolio summary
        embed.add_field(
            name="📊 Portfolio Summary",
            value=(
                f"🏘️ Properties: {len(user_properties)}\n"
                f"💰 Total Value: ${total_value:,.0f}\n"
                f"📈 Monthly Income: ${total_monthly_income:,}\n"
                f"💵 Total Earned: ${total_earned:,.0f}"
            ),
            inline=False
        )
        
        # Performance metrics
        annual_income = total_monthly_income * 12
        if total_value > 0:
            portfolio_roi = (annual_income / total_value * 100)
            embed.add_field(
                name="📈 Performance",
                value=f"Annual ROI: {portfolio_roi:.1f}%",
                inline=True
            )
        
        embed.set_footer(text="Properties generate income daily. Use /collect_rent to claim!")
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="collect_rent", description="Collect rent from your properties")
    async def collect_rent_slash(self, interaction: discord.Interaction):
        """Collect rent command"""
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
        
        user_properties = user_data.get('properties', [])
        
        if not user_properties:
            embed = discord.Embed(
                title="❌ No Properties",
                description="You don't own any properties! Use `/properties` to buy some.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        properties_data = self.load_properties()
        total_collected = 0
        collected_properties = []
        
        for i, prop in enumerate(user_properties):
            prop_id = prop.get('id')
            prop_info = properties_data.get(prop_id, {})
            
            # Check if rent can be collected (24 hour cooldown)
            last_income = prop.get('last_income')
            can_collect = True
            
            if last_income:
                last_income_time = datetime.fromisoformat(last_income)
                if datetime.now() - last_income_time < timedelta(hours=24):
                    can_collect = False
            
            if can_collect:
                monthly_income = prop_info.get('monthly_income', 0)
                daily_income = monthly_income / 30  # Convert monthly to daily
                
                # Apply global event multipliers
                if hasattr(self.bot, 'event_manager') and self.bot.event_manager:
                    daily_income *= self.bot.event_manager.get_property_multiplier()
                
                total_collected += daily_income
                
                # Update property data
                user_properties[i]['last_income'] = datetime.now().isoformat()
                user_properties[i]['total_income'] = prop.get('total_income', 0) + daily_income
                
                collected_properties.append((prop.get('name', prop_id), daily_income))
        
        if total_collected == 0:
            # Check time until next collection
            next_collection_times = []
            for prop in user_properties:
                last_income = prop.get('last_income')
                if last_income:
                    last_income_time = datetime.fromisoformat(last_income)
                    next_time = last_income_time + timedelta(hours=24)
                    remaining = next_time - datetime.now()
                    if remaining.total_seconds() > 0:
                        hours = int(remaining.total_seconds() // 3600)
                        minutes = int((remaining.total_seconds() % 3600) // 60)
                        next_collection_times.append(f"{hours}h {minutes}m")
            
            embed = discord.Embed(
                title="⏰ No Rent Available",
                description="You've already collected rent from all properties in the last 24 hours.",
                color=0xff9900
            )
            
            if next_collection_times:
                embed.add_field(
                    name="⏱️ Next Collection",
                    value=f"Available in: {min(next_collection_times)}",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed)
            return
        
        # Update user balance
        user_data['balance'] = user_data.get('balance', 0) + total_collected
        user_data['total_earned'] = user_data.get('total_earned', 0) + total_collected
        user_data['properties'] = user_properties
        
        self.data_manager.save_user_data(user_id, user_data)
        
        embed = discord.Embed(
            title="💰 Rent Collected!",
            description="You've successfully collected rent from your properties!",
            color=0x00ff00
        )
        
        property_text = ""
        for prop_name, income in collected_properties:
            property_text += f"🏠 {prop_name}: ${income:.2f}\n"
        
        embed.add_field(
            name="🏘️ Properties",
            value=property_text.strip(),
            inline=False
        )
        
        embed.add_field(
            name="💵 Total Collected",
            value=f"${total_collected:.2f}",
            inline=True
        )
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        
        embed.set_footer(text="Come back in 24 hours to collect more rent!")
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="sell_property", description="Sell one of your properties")
    async def sell_property_slash(self, interaction: discord.Interaction, property_name: str):
        """Sell property command"""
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
        
        user_properties = user_data.get('properties', [])
        
        if not user_properties:
            embed = discord.Embed(
                title="❌ No Properties",
                description="You don't own any properties to sell!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Find property to sell
        property_to_sell = None
        property_index = None
        
        for i, prop in enumerate(user_properties):
            if (prop.get('name', '').lower() == property_name.lower() or 
                prop.get('id', '').lower() == property_name.lower()):
                property_to_sell = prop
                property_index = i
                break
        
        if not property_to_sell:
            owned_properties = [p.get('name', p.get('id', 'Unknown')) for p in user_properties]
            embed = discord.Embed(
                title="❌ Property Not Found",
                description=f"You don't own '{property_name}'.\n\n**Your properties:** {', '.join(owned_properties)}",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Calculate sale price (market fluctuation)
        purchase_price = property_to_sell.get('purchase_price', 0)
        market_multiplier = random.uniform(0.8, 1.3)  # Can lose or gain value
        sale_price = purchase_price * market_multiplier
        
        # Transaction fee (5%)
        transaction_fee = sale_price * 0.05
        net_sale_price = sale_price - transaction_fee
        
        # Calculate profit/loss
        profit_loss = net_sale_price - purchase_price
        
        # Process sale
        user_properties.pop(property_index)
        user_data['properties'] = user_properties
        user_data['balance'] = user_data.get('balance', 0) + net_sale_price
        user_data['total_earned'] = user_data.get('total_earned', 0) + net_sale_price
        
        self.data_manager.save_user_data(user_id, user_data)
        
        embed = discord.Embed(
            title="🏠 Property Sold!",
            description=f"You sold **{property_to_sell.get('name', property_name)}**!",
            color=0x00ff00 if profit_loss >= 0 else 0xff9900
        )
        
        embed.add_field(
            name="💰 Purchase Price",
            value=f"${purchase_price:,}",
            inline=True
        )
        embed.add_field(
            name="💵 Sale Price",
            value=f"${sale_price:,.0f}",
            inline=True
        )
        embed.add_field(
            name="💸 Transaction Fee",
            value=f"${transaction_fee:.0f}",
            inline=True
        )
        embed.add_field(
            name="💳 Net Received",
            value=f"${net_sale_price:.0f}",
            inline=True
        )
        
        if profit_loss >= 0:
            embed.add_field(
                name="📈 Profit",
                value=f"${profit_loss:.0f}",
                inline=True
            )
        else:
            embed.add_field(
                name="📉 Loss",
                value=f"${abs(profit_loss):.0f}",
                inline=True
            )
        
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        
        # Total income earned from property
        total_income = property_to_sell.get('total_income', 0)
        if total_income > 0:
            embed.add_field(
                name="💰 Total Income Earned",
                value=f"${total_income:.2f}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(PropertyCommands(bot))

import discord
from discord.ext import commands
from discord import app_commands
import json
import random
from datetime import datetime, timedelta
from utils.data_manager import DataManager
from utils.price_engine import PriceEngine

class MarketCommands(commands.Cog):
    """Cryptocurrency market commands"""
    
    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
        self.price_engine = PriceEngine(self.data_manager)
        
        # Initialize default prices if they don't exist
        if not self.data_manager.load_prices():
            self.price_engine.initialize_default_prices()
    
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
    
    @commands.command(name='market_cmd')
    async def market_cmd(self, ctx):
        """Traditional command for market (for compatibility)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.reply(embed=embed, ephemeral=True)
            return
        
        await self._show_market(ctx)
    
    @app_commands.command(name="market", description="View cryptocurrency market prices")
    async def market_slash(self, interaction: discord.Interaction):
        """Market command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        await self._show_market(interaction)
    
    async def _show_market(self, interaction_or_ctx):
        """Show market prices (works with both slash and traditional commands)"""
        prices = self.data_manager.load_prices()
        
        if not prices:
            embed = discord.Embed(
                title="❌ Market Unavailable",
                description="The cryptocurrency market is currently unavailable. Please try again later.",
                color=0xff0000
            )
            if hasattr(interaction_or_ctx, 'response'):
                await interaction_or_ctx.response.send_message(embed=embed)
            else:
                await interaction_or_ctx.reply(embed=embed)
            return
        
        embed = discord.Embed(
            title="📈 Cryptocurrency Market",
            description="Current prices and 24h changes",
            color=0x00ff88
        )
        
        # Sort by market cap (price * circulating supply, approximated by price)
        sorted_coins = sorted(prices.items(), key=lambda x: x[1].get('price', 0), reverse=True)
        
        # Market overview
        total_market_value = sum(coin_data.get('price', 0) for coin_data in prices.values())
        gaining_coins = sum(1 for coin_data in prices.values() if coin_data.get('price_change', 0) > 0)
        losing_coins = len(prices) - gaining_coins
        
        embed.add_field(
            name="📊 Market Overview",
            value=f"💰 Market Cap: ${total_market_value:,.0f}\n📈 Gaining: {gaining_coins} coins\n📉 Losing: {losing_coins} coins",
            inline=False
        )
        
        # Top cryptocurrencies
        for i, (coin_name, coin_data) in enumerate(sorted_coins[:12]):  # Show top 12
            price = coin_data.get('price', 0)
            change = coin_data.get('price_change', 0)
            
            # Emoji based on change
            if change > 5:
                trend_emoji = "🚀"
            elif change > 0:
                trend_emoji = "📈"
            elif change < -5:
                trend_emoji = "💥"
            elif change < 0:
                trend_emoji = "📉"
            else:
                trend_emoji = "➡️"
            
            # Format change with color indication
            if change > 0:
                change_text = f"+{change:.2f}%"
            else:
                change_text = f"{change:.2f}%"
            
            embed.add_field(
                name=f"{trend_emoji} {coin_name}",
                value=f"${price:.2f}\n{change_text}",
                inline=True
            )
        
        # Add trading info
        embed.add_field(
            name="💡 How to Trade",
            value="• `/buy_crypto <coin> <amount>` - Buy cryptocurrency\n• `/sell_crypto <coin> <amount>` - Sell cryptocurrency\n• `/portfolio` - View your holdings",
            inline=False
        )
        
        # Market status
        current_time = datetime.now()
        embed.set_footer(text=f"Last updated: {current_time.strftime('%H:%M:%S')} | Prices update automatically")
        
        if hasattr(interaction_or_ctx, 'response'):
            await interaction_or_ctx.response.send_message(embed=embed)
        else:
            await interaction_or_ctx.reply(embed=embed)
    
    @app_commands.command(name="buy_crypto", description="Buy cryptocurrency")
    async def buy_crypto_slash(self, interaction: discord.Interaction, coin: str, amount: float):
        """Buy cryptocurrency command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        await self._buy_crypto(interaction, coin, amount)
    
    async def _buy_crypto(self, interaction, coin_name, amount):
        """Buy cryptocurrency logic"""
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
        
        # Validate amount
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be positive!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Load current prices
        prices = self.data_manager.load_prices()
        
        # Find coin (case insensitive)
        coin_data = None
        actual_coin_name = None
        
        for name, data in prices.items():
            if name.lower() == coin_name.lower():
                coin_data = data
                actual_coin_name = name
                break
        
        if not coin_data:
            available_coins = ", ".join(prices.keys())
            embed = discord.Embed(
                title="❌ Cryptocurrency Not Found",
                description=f"'{coin_name}' is not available for trading.\n\n**Available coins:** {available_coins}",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Calculate total cost
        price_per_coin = coin_data.get('price', 0)
        total_cost = price_per_coin * amount
        
        # Add trading fee (0.5%)
        trading_fee = total_cost * 0.005
        total_cost_with_fee = total_cost + trading_fee
        
        # Check if user has enough balance
        if user_data.get('balance', 0) < total_cost_with_fee:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${total_cost_with_fee:.2f} (including ${trading_fee:.2f} trading fee) to buy {amount} {actual_coin_name}, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Execute trade
        user_data['balance'] -= total_cost_with_fee
        user_data['total_spent'] = user_data.get('total_spent', 0) + total_cost_with_fee
        
        # Add to portfolio
        portfolio = user_data.get('portfolio', {})
        portfolio[actual_coin_name] = portfolio.get(actual_coin_name, 0) + amount
        user_data['portfolio'] = portfolio
        
        self.data_manager.save_user_data(user_id, user_data)
        
        embed = discord.Embed(
            title="✅ Purchase Successful!",
            description=f"You bought {amount} {actual_coin_name}!",
            color=0x00ff00
        )
        embed.add_field(
            name="💎 Amount",
            value=f"{amount} {actual_coin_name}",
            inline=True
        )
        embed.add_field(
            name="💰 Cost",
            value=f"${total_cost:.2f}",
            inline=True
        )
        embed.add_field(
            name="💸 Trading Fee",
            value=f"${trading_fee:.2f}",
            inline=True
        )
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        embed.add_field(
            name="📊 Average Price",
            value=f"${price_per_coin:.2f}",
            inline=True
        )
        embed.add_field(
            name="💼 Total Holdings",
            value=f"{portfolio[actual_coin_name]:.6f} {actual_coin_name}",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="sell_crypto", description="Sell cryptocurrency")
    async def sell_crypto_slash(self, interaction: discord.Interaction, coin: str, amount: float):
        """Sell cryptocurrency command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        await self._sell_crypto(interaction, coin, amount)
    
    async def _sell_crypto(self, interaction, coin_name, amount):
        """Sell cryptocurrency logic"""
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
        
        # Validate amount
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Amount must be positive!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        portfolio = user_data.get('portfolio', {})
        
        # Find coin in portfolio (case insensitive)
        actual_coin_name = None
        for coin in portfolio.keys():
            if coin.lower() == coin_name.lower():
                actual_coin_name = coin
                break
        
        if not actual_coin_name or portfolio.get(actual_coin_name, 0) <= 0:
            embed = discord.Embed(
                title="❌ No Holdings Found",
                description=f"You don't own any {coin_name}. Check `/portfolio` to see your holdings.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Check if user has enough to sell
        if portfolio[actual_coin_name] < amount:
            embed = discord.Embed(
                title="❌ Insufficient Holdings",
                description=f"You only have {portfolio[actual_coin_name]:.6f} {actual_coin_name}, but tried to sell {amount}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Get current price
        prices = self.data_manager.load_prices()
        coin_data = prices.get(actual_coin_name)
        
        if not coin_data:
            embed = discord.Embed(
                title="❌ Price Data Unavailable",
                description=f"Price data for {actual_coin_name} is currently unavailable.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Calculate sale value
        price_per_coin = coin_data.get('price', 0)
        gross_value = price_per_coin * amount
        
        # Trading fee (0.5%)
        trading_fee = gross_value * 0.005
        net_value = gross_value - trading_fee
        
        # Execute sale
        portfolio[actual_coin_name] -= amount
        if portfolio[actual_coin_name] <= 0:
            del portfolio[actual_coin_name]
        
        user_data['portfolio'] = portfolio
        user_data['balance'] = user_data.get('balance', 0) + net_value
        user_data['total_earned'] = user_data.get('total_earned', 0) + net_value
        
        self.data_manager.save_user_data(user_id, user_data)
        
        embed = discord.Embed(
            title="✅ Sale Successful!",
            description=f"You sold {amount} {actual_coin_name}!",
            color=0x00ff00
        )
        embed.add_field(
            name="💎 Amount Sold",
            value=f"{amount} {actual_coin_name}",
            inline=True
        )
        embed.add_field(
            name="💰 Gross Value",
            value=f"${gross_value:.2f}",
            inline=True
        )
        embed.add_field(
            name="💸 Trading Fee",
            value=f"${trading_fee:.2f}",
            inline=True
        )
        embed.add_field(
            name="💵 Net Received",
            value=f"${net_value:.2f}",
            inline=True
        )
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        
        remaining = portfolio.get(actual_coin_name, 0)
        embed.add_field(
            name="💼 Remaining Holdings",
            value=f"{remaining:.6f} {actual_coin_name}" if remaining > 0 else "None",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="portfolio", description="View your cryptocurrency portfolio")
    async def portfolio_slash(self, interaction: discord.Interaction):
        """Portfolio command"""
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
        
        portfolio = user_data.get('portfolio', {})
        
        if not portfolio:
            embed = discord.Embed(
                title="💼 Your Portfolio",
                description="Your portfolio is empty! Use `/buy_crypto` to start investing.",
                color=0x3498db
            )
            embed.add_field(
                name="💡 Getting Started",
                value="• Check `/market` for current prices\n• Use `/buy_crypto <coin> <amount>` to invest\n• Diversify your holdings for better returns",
                inline=False
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Get current prices
        prices = self.data_manager.load_prices()
        
        embed = discord.Embed(
            title="💼 Your Cryptocurrency Portfolio",
            description="Your current holdings and their values",
            color=0x3498db
        )
        
        total_portfolio_value = 0
        portfolio_items = []
        
        for coin, amount in portfolio.items():
            if amount > 0:
                coin_data = prices.get(coin, {})
                current_price = coin_data.get('price', 0)
                price_change = coin_data.get('price_change', 0)
                
                coin_value = amount * current_price
                total_portfolio_value += coin_value
                
                # Trend emoji
                if price_change > 0:
                    trend = f"📈 +{price_change:.2f}%"
                elif price_change < 0:
                    trend = f"📉 {price_change:.2f}%"
                else:
                    trend = "➡️ 0.00%"
                
                portfolio_items.append((coin_value, coin, amount, current_price, trend, coin_value))
        
        # Sort by value (highest first)
        portfolio_items.sort(key=lambda x: x[0], reverse=True)
        
        # Display portfolio
        for coin_value, coin, amount, current_price, trend, value in portfolio_items:
            percentage = (coin_value / total_portfolio_value * 100) if total_portfolio_value > 0 else 0
            
            embed.add_field(
                name=f"💎 {coin}",
                value=f"Amount: {amount:.6f}\nPrice: ${current_price:.2f}\nValue: ${coin_value:.2f}\n{trend}\n**{percentage:.1f}%** of portfolio",
                inline=True
            )
        
        # Portfolio summary
        wallet_balance = user_data.get('balance', 0)
        bank_balance = user_data.get('bank', 0)
        total_wealth = wallet_balance + bank_balance + total_portfolio_value
        
        embed.add_field(
            name="📊 Portfolio Summary",
            value=f"💰 Total Portfolio Value: ${total_portfolio_value:.2f}\n💳 Wallet Balance: ${wallet_balance:.2f}\n🏦 Bank Balance: ${bank_balance:.2f}\n💵 **Total Wealth: ${total_wealth:.2f}**",
            inline=False
        )
        
        # Performance indicator
        if total_portfolio_value > 1000:
            performance = "🚀 Excellent"
        elif total_portfolio_value > 500:
            performance = "📈 Good"
        elif total_portfolio_value > 100:
            performance = "📊 Fair"
        else:
            performance = "🌱 Starting"
        
        embed.add_field(
            name="🏆 Portfolio Status",
            value=performance,
            inline=True
        )
        
        embed.set_footer(text="Prices update automatically. Use /market to see current rates.")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(MarketCommands(bot))

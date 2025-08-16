#!/usr/bin/env python3
"""
Console testing utility for SimCoin bot functions
Allows testing bot functionality without Discord interface
"""

import asyncio
import json
import os
from datetime import datetime, timedelta
from utils.data_manager import DataManager
from utils.price_engine import PriceEngine
from utils.events import GlobalEventManager
from utils.seasonal import SeasonalManager

class ConsoleTester:
    """Console testing interface for SimCoin bot"""
    
    def __init__(self):
        self.data_manager = DataManager()
        self.price_engine = PriceEngine(self.data_manager)
        self.seasonal_manager = SeasonalManager()
        self.test_user_id = "123456789"  # Test user ID
        
    def print_banner(self):
        """Print welcome banner"""
        print("=" * 60)
        print("🎮 SimCoin Bot Console Tester")
        print("=" * 60)
        print("Test bot functionality without Discord interface")
        print("Type 'help' for available commands or 'exit' to quit")
        print("=" * 60)
    
    def print_help(self):
        """Print available commands"""
        commands = {
            "user": "Create/view test user profile",
            "balance": "Check user balance",
            "work": "Simulate work command",
            "mine": "Simulate mining command",
            "market": "View market prices",
            "update_prices": "Force price update",
            "buy <coin> <amount>": "Buy cryptocurrency",
            "sell <coin> <amount>": "Sell cryptocurrency",
            "portfolio": "View cryptocurrency portfolio",
            "events": "View active global events",
            "trigger_event": "Trigger random global event",
            "season": "Check current season",
            "shop": "View shop items",
            "buy_item <item_id>": "Buy shop item",
            "inventory": "View user inventory",
            "reset_user": "Reset test user data",
            "stats": "View bot statistics",
            "help": "Show this help message",
            "exit": "Exit the tester"
        }
        
        print("\n📋 Available Commands:")
        print("-" * 40)
        for cmd, desc in commands.items():
            print(f"  {cmd:<20} - {desc}")
        print()
    
    async def create_test_user(self):
        """Create a test user profile"""
        user_data = {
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
        
        self.data_manager.save_user_data(self.test_user_id, user_data)
        print(f"✅ Created test user with ID: {self.test_user_id}")
        print(f"💰 Starting balance: ${user_data['balance']:.2f}")
        return user_data
    
    async def view_user(self):
        """View test user profile"""
        user_data = self.data_manager.load_user_data(self.test_user_id)
        if not user_data:
            print("❌ Test user not found. Creating new user...")
            return await self.create_test_user()
        
        print(f"\n👤 Test User Profile (ID: {self.test_user_id})")
        print("-" * 40)
        print(f"💰 Balance: ${user_data.get('balance', 0):.2f}")
        print(f"🏦 Bank: ${user_data.get('bank', 0):.2f}")
        print(f"📊 Level: {user_data.get('level', 1)}")
        print(f"⭐ XP: {user_data.get('xp', 0)}")
        print(f"💼 Job: {user_data.get('job', 'None')}")
        print(f"🏆 Reputation: {user_data.get('reputation', 0)}")
        
        portfolio = user_data.get('portfolio', {})
        if portfolio:
            print(f"\n💎 Cryptocurrency Portfolio:")
            for coin, amount in portfolio.items():
                print(f"  {coin}: {amount:.4f}")
        
        inventory = user_data.get('inventory', {})
        if inventory:
            print(f"\n🎒 Inventory:")
            for item, quantity in inventory.items():
                print(f"  {item}: {quantity}")
        
        return user_data
    
    async def simulate_work(self):
        """Simulate work command"""
        user_data = self.data_manager.load_user_data(self.test_user_id)
        if not user_data:
            await self.create_test_user()
            user_data = self.data_manager.load_user_data(self.test_user_id)
        
        # Check cooldown
        last_work = user_data.get('last_work')
        if last_work:
            last_work_time = datetime.fromisoformat(last_work)
            if datetime.now() - last_work_time < timedelta(hours=1):
                remaining = timedelta(hours=1) - (datetime.now() - last_work_time)
                print(f"⏰ Work on cooldown. Try again in {remaining.seconds//60} minutes.")
                return
        
        # Calculate earnings
        base_earnings = 50 + (user_data.get('level', 1) * 5)
        earnings = base_earnings * (1 + random.uniform(-0.2, 0.3))
        
        # Update user data
        user_data['balance'] = user_data.get('balance', 0) + earnings
        user_data['total_earned'] = user_data.get('total_earned', 0) + earnings
        user_data['xp'] = user_data.get('xp', 0) + 10
        user_data['last_work'] = datetime.now().isoformat()
        
        self.data_manager.save_user_data(self.test_user_id, user_data)
        
        print(f"💼 Work completed!")
        print(f"💰 Earned: ${earnings:.2f}")
        print(f"⭐ XP gained: 10")
        print(f"💳 New balance: ${user_data['balance']:.2f}")
    
    async def simulate_mine(self):
        """Simulate mining command"""
        import random
        
        user_data = self.data_manager.load_user_data(self.test_user_id)
        if not user_data:
            await self.create_test_user()
            user_data = self.data_manager.load_user_data(self.test_user_id)
        
        # Check cooldown
        last_mine = user_data.get('last_mine')
        if last_mine:
            last_mine_time = datetime.fromisoformat(last_mine)
            if datetime.now() - last_mine_time < timedelta(hours=2):
                remaining = timedelta(hours=2) - (datetime.now() - last_mine_time)
                print(f"⏰ Mining on cooldown. Try again in {remaining.seconds//3600}h {(remaining.seconds%3600)//60}m.")
                return
        
        # Mining simulation
        coins = ['Bitcoin', 'Ethereum', 'Litecoin', 'Dogecoin']
        mined_coin = random.choice(coins)
        amount = random.uniform(0.001, 0.01)
        
        # Update portfolio
        portfolio = user_data.get('portfolio', {})
        portfolio[mined_coin] = portfolio.get(mined_coin, 0) + amount
        user_data['portfolio'] = portfolio
        user_data['xp'] = user_data.get('xp', 0) + 15
        user_data['last_mine'] = datetime.now().isoformat()
        
        self.data_manager.save_user_data(self.test_user_id, user_data)
        
        print(f"⛏️ Mining completed!")
        print(f"💎 Mined: {amount:.4f} {mined_coin}")
        print(f"⭐ XP gained: 15")
    
    async def view_market(self):
        """View current market prices"""
        prices = self.data_manager.load_prices()
        
        print(f"\n📈 Cryptocurrency Market")
        print("-" * 50)
        print(f"{'Coin':<15} {'Price':<12} {'24h Change':<12}")
        print("-" * 50)
        
        for coin_name, coin_data in prices.items():
            price = coin_data.get('price', 0)
            change = coin_data.get('price_change', 0)
            change_color = "📈" if change > 0 else "📉" if change < 0 else "➡️"
            
            print(f"{coin_name:<15} ${price:<11.2f} {change_color} {change:+.1f}%")
    
    async def update_market_prices(self):
        """Force update market prices"""
        print("🔄 Updating market prices...")
        await self.price_engine.update_all_prices()
        print("✅ Market prices updated!")
        await self.view_market()
    
    async def buy_crypto(self, coin_name, amount):
        """Simulate buying cryptocurrency"""
        user_data = self.data_manager.load_user_data(self.test_user_id)
        if not user_data:
            await self.create_test_user()
            user_data = self.data_manager.load_user_data(self.test_user_id)
        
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
            print(f"❌ Cryptocurrency '{coin_name}' not found!")
            return
        
        try:
            amount = float(amount)
            if amount <= 0:
                print("❌ Amount must be positive!")
                return
        except ValueError:
            print("❌ Invalid amount!")
            return
        
        total_cost = coin_data['price'] * amount
        
        if user_data.get('balance', 0) < total_cost:
            print(f"❌ Insufficient funds! Need ${total_cost:.2f}, have ${user_data.get('balance', 0):.2f}")
            return
        
        # Execute purchase
        user_data['balance'] -= total_cost
        user_data['total_spent'] = user_data.get('total_spent', 0) + total_cost
        
        portfolio = user_data.get('portfolio', {})
        portfolio[actual_coin_name] = portfolio.get(actual_coin_name, 0) + amount
        user_data['portfolio'] = portfolio
        
        self.data_manager.save_user_data(self.test_user_id, user_data)
        
        print(f"✅ Purchase successful!")
        print(f"💎 Bought: {amount:.4f} {actual_coin_name}")
        print(f"💰 Cost: ${total_cost:.2f}")
        print(f"💳 New balance: ${user_data['balance']:.2f}")
    
    async def view_stats(self):
        """View bot statistics"""
        all_users = self.data_manager.get_all_users()
        prices = self.data_manager.load_prices()
        
        print(f"\n📊 Bot Statistics")
        print("-" * 30)
        print(f"👥 Total Users: {len(all_users)}")
        print(f"💎 Cryptocurrencies: {len(prices)}")
        print(f"🌍 Current Season: {self.seasonal_manager.get_current_season()}")
        
        # Calculate total economy value
        total_balance = sum(user.get('balance', 0) for user in all_users.values())
        total_bank = sum(user.get('bank', 0) for user in all_users.values())
        
        print(f"💰 Total Economy: ${(total_balance + total_bank):.2f}")
        print(f"💳 Circulating: ${total_balance:.2f}")
        print(f"🏦 Banked: ${total_bank:.2f}")
    
    async def run(self):
        """Main console loop"""
        self.print_banner()
        
        while True:
            try:
                command = input("\n💻 SimCoin> ").strip().lower()
                
                if command == "exit":
                    print("👋 Goodbye!")
                    break
                elif command == "help":
                    self.print_help()
                elif command == "user":
                    await self.view_user()
                elif command == "balance":
                    user_data = await self.view_user()
                elif command == "work":
                    await self.simulate_work()
                elif command == "mine":
                    await self.simulate_mine()
                elif command == "market":
                    await self.view_market()
                elif command == "update_prices":
                    await self.update_market_prices()
                elif command.startswith("buy "):
                    parts = command.split()
                    if len(parts) >= 3:
                        coin = parts[1]
                        amount = parts[2]
                        await self.buy_crypto(coin, amount)
                    else:
                        print("❌ Usage: buy <coin> <amount>")
                elif command == "portfolio":
                    user_data = self.data_manager.load_user_data(self.test_user_id)
                    if user_data and user_data.get('portfolio'):
                        print("\n💎 Your Portfolio:")
                        prices = self.data_manager.load_prices()
                        total_value = 0
                        for coin, amount in user_data['portfolio'].items():
                            price = prices.get(coin, {}).get('price', 0)
                            value = amount * price
                            total_value += value
                            print(f"  {coin}: {amount:.4f} (${value:.2f})")
                        print(f"\n💰 Total Portfolio Value: ${total_value:.2f}")
                    else:
                        print("📪 No cryptocurrencies in portfolio")
                elif command == "stats":
                    await self.view_stats()
                elif command == "season":
                    season = self.seasonal_manager.get_current_season()
                    print(f"🍂 Current Season: {season}")
                elif command == "reset_user":
                    self.data_manager.delete_user_data(self.test_user_id)
                    print("🗑️ Test user data reset!")
                elif command == "":
                    continue
                else:
                    print(f"❌ Unknown command: {command}")
                    print("Type 'help' for available commands")
                    
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")

if __name__ == "__main__":
    import random
    
    tester = ConsoleTester()
    asyncio.run(tester.run())

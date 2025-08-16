import random
import json
import aiohttp
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from utils.data_manager import DataManager

class PriceEngine:
    """Handles cryptocurrency price generation and updates"""
    
    def __init__(self, data_manager: DataManager):
        self.data_manager = data_manager
        self.webhook_url = None  # Can be set for price notifications
        
        # Market volatility settings
        self.base_volatility = 0.05  # 5% base volatility
        self.max_volatility = 0.15   # 15% maximum volatility
        self.trend_persistence = 0.7  # 70% chance trends continue
        
    def initialize_default_prices(self):
        """Initialize default cryptocurrency prices"""
        default_cryptos = {
            "Bitcoin": {
                "price": 45000.0,
                "price_change": 0.0,
                "volume": 28000000000,
                "market_cap": 850000000000,
                "symbol": "BTC",
                "last_update": datetime.now().isoformat(),
                "trend": "neutral",
                "volatility": 0.08
            },
            "Ethereum": {
                "price": 3200.0,
                "price_change": 0.0,
                "volume": 15000000000,
                "market_cap": 380000000000,
                "symbol": "ETH",
                "last_update": datetime.now().isoformat(),
                "trend": "neutral",
                "volatility": 0.10
            },
            "Litecoin": {
                "price": 180.0,
                "price_change": 0.0,
                "volume": 2000000000,
                "market_cap": 13000000000,
                "symbol": "LTC",
                "last_update": datetime.now().isoformat(),
                "trend": "neutral",
                "volatility": 0.12
            },
            "Dogecoin": {
                "price": 0.25,
                "price_change": 0.0,
                "volume": 800000000,
                "market_cap": 33000000000,
                "symbol": "DOGE",
                "last_update": datetime.now().isoformat(),
                "trend": "neutral",
                "volatility": 0.15
            },
            "Cardano": {
                "price": 1.20,
                "price_change": 0.0,
                "volume": 3000000000,
                "market_cap": 40000000000,
                "symbol": "ADA",
                "last_update": datetime.now().isoformat(),
                "trend": "neutral",
                "volatility": 0.11
            },
            "Polkadot": {
                "price": 28.50,
                "price_change": 0.0,
                "volume": 1500000000,
                "market_cap": 28000000000,
                "symbol": "DOT",
                "last_update": datetime.now().isoformat(),
                "trend": "neutral",
                "volatility": 0.13
            },
            "Chainlink": {
                "price": 24.80,
                "price_change": 0.0,
                "volume": 1200000000,
                "market_cap": 11000000000,
                "symbol": "LINK",
                "last_update": datetime.now().isoformat(),
                "trend": "neutral",
                "volatility": 0.14
            },
            "Stellar": {
                "price": 0.35,
                "price_change": 0.0,
                "volume": 600000000,
                "market_cap": 8500000000,
                "symbol": "XLM",
                "last_update": datetime.now().isoformat(),
                "trend": "neutral",
                "volatility": 0.16
            }
        }
        
        # Save default prices
        self.data_manager.save_prices(default_cryptos)
        print("Initialized default cryptocurrency prices")
    
    async def update_all_prices(self):
        """Update all cryptocurrency prices"""
        try:
            prices = self.data_manager.load_prices()
            
            if not prices:
                self.initialize_default_prices()
                prices = self.data_manager.load_prices()
            
            # Apply global market conditions
            market_condition = self._get_market_condition()
            
            updated_prices = {}
            significant_changes = []
            
            for coin_name, coin_data in prices.items():
                old_price = coin_data.get('price', 0)
                new_price, price_change = self._calculate_new_price(coin_data, market_condition)
                
                # Update coin data
                updated_coin_data = coin_data.copy()
                updated_coin_data.update({
                    "price": new_price,
                    "price_change": price_change,
                    "last_update": datetime.now().isoformat(),
                    "volume": self._update_volume(coin_data.get('volume', 0), price_change),
                    "market_cap": new_price * coin_data.get('circulating_supply', 1000000000)
                })
                
                # Update trend based on recent price changes
                updated_coin_data["trend"] = self._update_trend(coin_data.get('trend', 'neutral'), price_change)
                
                updated_prices[coin_name] = updated_coin_data
                
                # Track significant changes for notifications
                if abs(price_change) >= 10:
                    significant_changes.append({
                        "coin": coin_name,
                        "old_price": old_price,
                        "new_price": new_price,
                        "change": price_change
                    })
            
            # Save updated prices
            self.data_manager.save_prices(updated_prices)
            
            # Send webhook notification if significant changes occurred
            if significant_changes and self.webhook_url:
                await self._send_price_notification(significant_changes, market_condition)
            
            print(f"Updated prices for {len(updated_prices)} cryptocurrencies")
            
        except Exception as e:
            print(f"Error updating prices: {e}")
    
    def _calculate_new_price(self, coin_data: Dict[str, Any], market_condition: str) -> tuple:
        """Calculate new price for a cryptocurrency"""
        current_price = coin_data.get('price', 0)
        base_volatility = coin_data.get('volatility', self.base_volatility)
        current_trend = coin_data.get('trend', 'neutral')
        
        # Market condition effects
        market_multipliers = {
            'bull': 1.2,
            'bear': 0.8,
            'neutral': 1.0,
            'volatile': 1.5
        }
        
        volatility = base_volatility * market_multipliers.get(market_condition, 1.0)
        
        # Trend persistence
        trend_bias = 0
        if current_trend == 'bullish':
            trend_bias = 0.02 if random.random() < self.trend_persistence else -0.01
        elif current_trend == 'bearish':
            trend_bias = -0.02 if random.random() < self.trend_persistence else 0.01
        
        # Generate price change
        random_change = random.gauss(0, volatility)  # Normal distribution
        trend_influence = trend_bias
        
        # Combine factors
        total_change = random_change + trend_influence
        
        # Apply bounds to prevent extreme changes
        total_change = max(-0.2, min(0.2, total_change))  # Cap at ±20%
        
        # Calculate new price
        new_price = current_price * (1 + total_change)
        new_price = max(0.01, new_price)  # Prevent negative prices
        
        # Calculate percentage change
        price_change = (total_change * 100)
        
        return new_price, price_change
    
    def _get_market_condition(self) -> str:
        """Determine current market condition"""
        # Simple market condition logic
        rand = random.random()
        
        if rand < 0.05:
            return 'volatile'  # 5% chance of high volatility
        elif rand < 0.25:
            return 'bull'     # 20% chance of bull market
        elif rand < 0.45:
            return 'bear'     # 20% chance of bear market
        else:
            return 'neutral'  # 55% chance of neutral market
    
    def _update_trend(self, current_trend: str, price_change: float) -> str:
        """Update trend based on price change"""
        if price_change > 5:
            return 'bullish'
        elif price_change < -5:
            return 'bearish'
        elif abs(price_change) < 1:
            return 'neutral'
        else:
            return current_trend  # Keep current trend for small changes
    
    def _update_volume(self, current_volume: float, price_change: float) -> float:
        """Update trading volume based on price change"""
        # Higher volatility generally increases volume
        volatility_factor = 1 + (abs(price_change) / 100)
        volume_change = random.uniform(0.8, 1.2) * volatility_factor
        
        new_volume = current_volume * volume_change
        return max(current_volume * 0.5, new_volume)  # Volume can't drop below 50%
    
    async def trigger_market_event(self, event_type: str, severity: float = 0.1):
        """Trigger a market-wide event"""
        try:
            prices = self.data_manager.load_prices()
            
            if not prices:
                return False
            
            event_effects = {
                'crash': lambda p: p * (1 - severity),
                'pump': lambda p: p * (1 + severity),
                'volatility': lambda p: p * (1 + random.uniform(-severity, severity)),
                'correction': lambda p: p * (1 - severity * 0.5)
            }
            
            if event_type not in event_effects:
                return False
            
            effect_function = event_effects[event_type]
            updated_prices = {}
            
            for coin_name, coin_data in prices.items():
                old_price = coin_data.get('price', 0)
                new_price = effect_function(old_price)
                
                # Calculate price change
                price_change = ((new_price - old_price) / old_price * 100) if old_price > 0 else 0
                
                # Update coin data
                updated_coin_data = coin_data.copy()
                updated_coin_data.update({
                    "price": new_price,
                    "price_change": price_change,
                    "last_update": datetime.now().isoformat(),
                    "last_event": event_type
                })
                
                updated_prices[coin_name] = updated_coin_data
            
            # Save updated prices
            self.data_manager.save_prices(updated_prices)
            
            # Send notification
            if self.webhook_url:
                await self._send_event_notification(event_type, severity)
            
            print(f"Triggered market event: {event_type} with severity {severity}")
            return True
            
        except Exception as e:
            print(f"Error triggering market event: {e}")
            return False
    
    async def _send_price_notification(self, changes: list, market_condition: str):
        """Send webhook notification for significant price changes"""
        try:
            if not self.webhook_url:
                return
            
            embed_data = {
                "title": "📊 Significant Market Movement",
                "description": f"Market condition: {market_condition.title()}",
                "color": 0x00ff00 if market_condition == 'bull' else 0xff0000 if market_condition == 'bear' else 0x3498db,
                "fields": [],
                "timestamp": datetime.utcnow().isoformat(),
                "footer": {"text": "SimCoin Market Update"}
            }
            
            for change in changes[:5]:  # Limit to top 5 changes
                emoji = "🚀" if change['change'] > 0 else "📉"
                embed_data["fields"].append({
                    "name": f"{emoji} {change['coin']}",
                    "value": f"${change['old_price']:.2f} → ${change['new_price']:.2f} ({change['change']:+.1f}%)",
                    "inline": True
                })
            
            webhook_data = {"embeds": [embed_data]}
            
            async with aiohttp.ClientSession() as session:
                async with session.post(self.webhook_url, json=webhook_data) as resp:
                    if resp.status == 204:
                        print("Price notification sent successfully")
                    else:
                        print(f"Failed to send price notification: {resp.status}")
                        
        except Exception as e:
            print(f"Error sending price notification: {e}")
    
    async def _send_event_notification(self, event_type: str, severity: float):
        """Send webhook notification for market events"""
        try:
            if not self.webhook_url:
                return
            
            event_colors = {
                'crash': 0xff0000,
                'pump': 0x00ff00,
                'volatility': 0xff9900,
                'correction': 0x3498db
            }
            
            event_emojis = {
                'crash': '💥',
                'pump': '🚀',
                'volatility': '⚡',
                'correction': '🔧'
            }
            
            embed_data = {
                "title": f"{event_emojis.get(event_type, '📈')} Market Event: {event_type.title()}",
                "description": f"A market-wide {event_type} event has been triggered with {severity*100:.0f}% severity.",
                "color": event_colors.get(event_type, 0x3498db),
                "timestamp": datetime.utcnow().isoformat(),
                "footer": {"text": "SimCoin Market Event"}
            }
            
            webhook_data = {"embeds": [embed_data]}
            
            async with aiohttp.ClientSession() as session:
                async with session.post(self.webhook_url, json=webhook_data) as resp:
                    if resp.status == 204:
                        print("Event notification sent successfully")
                    else:
                        print(f"Failed to send event notification: {resp.status}")
                        
        except Exception as e:
            print(f"Error sending event notification: {e}")
    
    def set_webhook_url(self, url: str):
        """Set webhook URL for notifications"""
        self.webhook_url = url
    
    def get_market_summary(self) -> Dict[str, Any]:
        """Get market summary statistics"""
        try:
            prices = self.data_manager.load_prices()
            
            if not prices:
                return {}
            
            total_market_cap = sum(coin.get('market_cap', 0) for coin in prices.values())
            total_volume = sum(coin.get('volume', 0) for coin in prices.values())
            
            price_changes = [coin.get('price_change', 0) for coin in prices.values()]
            avg_change = sum(price_changes) / len(price_changes) if price_changes else 0
            
            gaining_coins = sum(1 for change in price_changes if change > 0)
            losing_coins = sum(1 for change in price_changes if change < 0)
            
            return {
                "total_coins": len(prices),
                "total_market_cap": total_market_cap,
                "total_volume": total_volume,
                "average_change": avg_change,
                "gaining_coins": gaining_coins,
                "losing_coins": losing_coins,
                "neutral_coins": len(prices) - gaining_coins - losing_coins,
                "last_update": datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Error getting market summary: {e}")
            return {}
    
    async def send_webhook_notification(self, title: str, description: str, color: int):
        """Send a custom webhook notification"""
        try:
            if not self.webhook_url:
                return
            
            embed_data = {
                "title": title,
                "description": description,
                "color": color,
                "timestamp": datetime.utcnow().isoformat(),
                "footer": {"text": "SimCoin Bot"}
            }
            
            webhook_data = {"embeds": [embed_data]}
            
            async with aiohttp.ClientSession() as session:
                async with session.post(self.webhook_url, json=webhook_data) as resp:
                    if resp.status == 204:
                        print(f"Custom notification sent: {title}")
                    else:
                        print(f"Failed to send custom notification: {resp.status}")
                        
        except Exception as e:
            print(f"Error sending custom notification: {e}")

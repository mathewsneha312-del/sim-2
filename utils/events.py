import random
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from utils.data_manager import DataManager

class GlobalEventManager:
    """Manages global events that affect all users"""
    
    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
        self.active_events = {}
        
        # Load existing events
        self._load_events()
        
        # Event configurations
        self.event_configs = {
            'coin_rain': {
                'name': 'Coin Rain',
                'description': 'Money falls from the sky! All earning commands give 50% more coins.',
                'duration': 60,  # minutes
                'probability': 0.15,
                'effects': {
                    'work_multiplier': 1.5,
                    'mine_multiplier': 1.3,
                    'daily_multiplier': 1.4
                }
            },
            'double_xp': {
                'name': 'Double XP Weekend',
                'description': 'Gain double experience from all activities!',
                'duration': 120,
                'probability': 0.10,
                'effects': {
                    'xp_multiplier': 2.0
                }
            },
            'market_volatility': {
                'name': 'Market Volatility',
                'description': 'Cryptocurrency prices are extra volatile!',
                'duration': 90,
                'probability': 0.20,
                'effects': {
                    'price_volatility': 2.0,
                    'trading_volume': 1.8
                }
            },
            'lucky_day': {
                'name': 'Lucky Day',
                'description': 'Gambling and games have better odds today!',
                'duration': 180,
                'probability': 0.08,
                'effects': {
                    'gambling_multiplier': 1.25,
                    'luck_bonus': 0.15
                }
            },
            'work_bonus': {
                'name': 'Economic Boom',
                'description': 'Companies are hiring! Work pays 100% more.',
                'duration': 45,
                'probability': 0.12,
                'effects': {
                    'work_multiplier': 2.0
                }
            },
            'mining_boost': {
                'name': 'Mining Fever',
                'description': 'Mining equipment is super efficient! Double mining rewards.',
                'duration': 75,
                'probability': 0.10,
                'effects': {
                    'mine_multiplier': 2.0,
                    'mining_success_rate': 1.2
                }
            },
            'property_boom': {
                'name': 'Real Estate Boom',
                'description': 'Property values are soaring! Double rental income.',
                'duration': 120,
                'probability': 0.08,
                'effects': {
                    'property_multiplier': 2.0,
                    'rent_multiplier': 2.0
                }
            },
            'bank_interest': {
                'name': 'High Interest Rates',
                'description': 'Banks are offering amazing interest rates!',
                'duration': 240,
                'probability': 0.06,
                'effects': {
                    'interest_multiplier': 3.0
                }
            }
        }
    
    def _load_events(self):
        """Load active events from storage"""
        try:
            self.active_events = self.data_manager.load_global_events()
            # Clean up expired events
            self.cleanup_expired_events()
        except Exception as e:
            print(f"Error loading events: {e}")
            self.active_events = {}
    
    def _save_events(self):
        """Save active events to storage"""
        try:
            self.data_manager.save_global_events(self.active_events)
        except Exception as e:
            print(f"Error saving events: {e}")
    
    def check_random_events(self):
        """Check if random events should be triggered"""
        try:
            current_time = datetime.now()
            
            # Don't trigger new events if we already have too many active
            if len(self.active_events) >= 3:
                return
            
            # Check each event type for random trigger
            for event_type, config in self.event_configs.items():
                if event_type in self.active_events:
                    continue  # Event already active
                
                # Random chance to trigger event
                if random.random() < config['probability']:
                    self.trigger_event(event_type)
                    break  # Only trigger one event per check
        
        except Exception as e:
            print(f"Error checking random events: {e}")
    
    def trigger_event(self, event_type: str, admin_triggered: bool = False) -> bool:
        """Trigger a global event"""
        try:
            if event_type not in self.event_configs:
                return False
            
            if event_type in self.active_events:
                return False  # Event already active
            
            config = self.event_configs[event_type]
            current_time = datetime.now()
            end_time = current_time + timedelta(minutes=config['duration'])
            
            event_data = {
                'name': config['name'],
                'description': config['description'],
                'start_time': current_time.isoformat(),
                'end_time': end_time.isoformat(),
                'effects': config['effects'],
                'admin_triggered': admin_triggered
            }
            
            self.active_events[event_type] = event_data
            self._save_events()
            
            # Announce the event
            if hasattr(self.bot, 'announce_event'):
                asyncio.create_task(self.bot.announce_event(config['name'], config['description']))
            
            print(f"Global event triggered: {config['name']}")
            return True
        
        except Exception as e:
            print(f"Error triggering event {event_type}: {e}")
            return False
    
    def end_event(self, event_type: str) -> bool:
        """Manually end an event"""
        try:
            if event_type in self.active_events:
                del self.active_events[event_type]
                self._save_events()
                print(f"Global event ended: {event_type}")
                return True
            return False
        except Exception as e:
            print(f"Error ending event {event_type}: {e}")
            return False
    
    def cleanup_expired_events(self):
        """Remove expired events"""
        try:
            current_time = datetime.now()
            expired_events = []
            
            for event_type, event_data in self.active_events.items():
                end_time = datetime.fromisoformat(event_data['end_time'])
                if current_time >= end_time:
                    expired_events.append(event_type)
            
            for event_type in expired_events:
                del self.active_events[event_type]
                print(f"Global event expired: {event_type}")
            
            if expired_events:
                self._save_events()
        
        except Exception as e:
            print(f"Error cleaning up expired events: {e}")
    
    def get_active_events(self) -> Dict[str, Any]:
        """Get list of currently active events"""
        self.cleanup_expired_events()
        return self.active_events.copy()
    
    def is_event_active(self, event_type: str) -> bool:
        """Check if a specific event is active"""
        self.cleanup_expired_events()
        return event_type in self.active_events
    
    def get_work_multiplier(self) -> float:
        """Get current work earnings multiplier"""
        multiplier = 1.0
        for event_data in self.active_events.values():
            effects = event_data.get('effects', {})
            multiplier *= effects.get('work_multiplier', 1.0)
        return multiplier
    
    def get_mining_multiplier(self) -> float:
        """Get current mining earnings multiplier"""
        multiplier = 1.0
        for event_data in self.active_events.values():
            effects = event_data.get('effects', {})
            multiplier *= effects.get('mine_multiplier', 1.0)
        return multiplier
    
    def get_gambling_multiplier(self) -> float:
        """Get current gambling winnings multiplier"""
        multiplier = 1.0
        for event_data in self.active_events.values():
            effects = event_data.get('effects', {})
            multiplier *= effects.get('gambling_multiplier', 1.0)
        return multiplier
    
    def get_property_multiplier(self) -> float:
        """Get current property income multiplier"""
        multiplier = 1.0
        for event_data in self.active_events.values():
            effects = event_data.get('effects', {})
            multiplier *= effects.get('property_multiplier', 1.0)
        return multiplier
    
    def get_xp_multiplier(self) -> float:
        """Get current XP gain multiplier"""
        multiplier = 1.0
        for event_data in self.active_events.values():
            effects = event_data.get('effects', {})
            multiplier *= effects.get('xp_multiplier', 1.0)
        return multiplier
    
    def get_crime_multiplier(self) -> float:
        """Get current crime earnings multiplier"""
        multiplier = 1.0
        for event_data in self.active_events.values():
            effects = event_data.get('effects', {})
            # Crime might benefit from general economic booms
            multiplier *= effects.get('work_multiplier', 1.0) ** 0.5  # Reduced effect
        return multiplier
    
    def get_luck_bonus(self) -> float:
        """Get current luck bonus for random events"""
        bonus = 0.0
        for event_data in self.active_events.values():
            effects = event_data.get('effects', {})
            bonus += effects.get('luck_bonus', 0.0)
        return bonus
    
    def trigger_admin_event(self, event_type: str) -> bool:
        """Trigger an event via admin command"""
        return self.trigger_event(event_type, admin_triggered=True)
    
    def get_event_status_embed_data(self) -> Dict[str, Any]:
        """Get embed data for displaying active events"""
        active_events = self.get_active_events()
        
        if not active_events:
            return {
                "title": "🌟 Global Events",
                "description": "No global events are currently active.",
                "color": 0x95a5a6,
                "fields": []
            }
        
        embed_data = {
            "title": "🌟 Active Global Events",
            "description": f"{len(active_events)} event(s) currently affecting all users!",
            "color": 0xf1c40f,
            "fields": []
        }
        
        for event_type, event_data in active_events.items():
            end_time = datetime.fromisoformat(event_data['end_time'])
            remaining = end_time - datetime.now()
            
            hours = remaining.seconds // 3600
            minutes = (remaining.seconds % 3600) // 60
            
            field_value = f"{event_data['description']}\n⏰ {hours}h {minutes}m remaining"
            
            embed_data["fields"].append({
                "name": f"✨ {event_data['name']}",
                "value": field_value,
                "inline": True
            })
        
        return embed_data
    
    def apply_event_effects_to_user_action(self, action_type: str, base_amount: float) -> float:
        """Apply event effects to user actions"""
        try:
            multiplier = 1.0
            
            if action_type == 'work':
                multiplier = self.get_work_multiplier()
            elif action_type == 'mine':
                multiplier = self.get_mining_multiplier()
            elif action_type == 'gambling':
                multiplier = self.get_gambling_multiplier()
            elif action_type == 'property':
                multiplier = self.get_property_multiplier()
            
            return base_amount * multiplier
        
        except Exception as e:
            print(f"Error applying event effects: {e}")
            return base_amount
    
    def schedule_special_event(self, event_name: str, start_time: datetime, duration_minutes: int, effects: Dict[str, float]):
        """Schedule a special event (for holidays, etc.)"""
        try:
            event_type = f"special_{event_name.lower().replace(' ', '_')}"
            end_time = start_time + timedelta(minutes=duration_minutes)
            
            event_data = {
                'name': event_name,
                'description': f"Special event: {event_name}",
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat(),
                'effects': effects,
                'admin_triggered': True,
                'special': True
            }
            
            self.active_events[event_type] = event_data
            self._save_events()
            
            print(f"Scheduled special event: {event_name}")
            return True
        
        except Exception as e:
            print(f"Error scheduling special event: {e}")
            return False

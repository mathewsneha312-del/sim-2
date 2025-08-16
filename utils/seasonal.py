import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from utils.data_manager import DataManager

class SeasonalManager:
    """Manages seasonal events, bonuses, and content"""
    
    def __init__(self):
        self.data_manager = DataManager()
        self.seasonal_file = "data/seasonal_data.json"
        self.current_season_data = self._load_seasonal_data()
        
        # Season definitions
        self.seasons = {
            'Spring': {
                'months': [3, 4, 5],
                'emoji': '🌸',
                'description': 'Season of growth and renewal',
                'bonuses': {
                    'work': 1.15,
                    'mining': 1.10,
                    'daily': 1.20,
                    'xp': 1.25
                },
                'special_items': ['Spring Flowers', 'Gardening Tools', 'Fresh Start Package'],
                'special_jobs': ['Gardener', 'Park Ranger', 'Farmer']
            },
            'Summer': {
                'months': [6, 7, 8],
                'emoji': '☀️',
                'description': 'Hot season of activity and energy',
                'bonuses': {
                    'work': 1.25,
                    'gambling': 1.15,
                    'property': 1.20,
                    'energy': 1.30
                },
                'special_items': ['Sunglasses', 'Beach Gear', 'Summer Vacation'],
                'special_jobs': ['Lifeguard', 'Tour Guide', 'Ice Cream Vendor']
            },
            'Fall': {
                'months': [9, 10, 11],
                'emoji': '🍂',
                'description': 'Season of harvest and preparation',
                'bonuses': {
                    'work': 1.10,
                    'mining': 1.25,
                    'trading': 1.20,
                    'wisdom': 1.15
                },
                'special_items': ['Autumn Leaves', 'Harvest Basket', 'Cozy Sweater'],
                'special_jobs': ['Harvester', 'Teacher', 'Accountant']
            },
            'Winter': {
                'months': [12, 1, 2],
                'emoji': '❄️',
                'description': 'Cold season of reflection and planning',
                'bonuses': {
                    'daily': 1.30,
                    'property': 1.15,
                    'banking': 1.25,
                    'patience': 1.20
                },
                'special_items': ['Winter Coat', 'Hot Chocolate', 'Holiday Decorations'],
                'special_jobs': ['Snow Cleaner', 'Holiday Helper', 'Indoor Decorator']
            }
        }
        
        # Holiday definitions
        self.holidays = {
            'New Year': {
                'date': (1, 1),
                'duration_days': 3,
                'bonuses': {'daily': 2.0, 'work': 1.5, 'xp': 2.0},
                'special_message': '🎊 Happy New Year! Double daily bonuses!'
            },
            'Valentine\'s Day': {
                'date': (2, 14),
                'duration_days': 1,
                'bonuses': {'gift': 1.5, 'marriage': 2.0},
                'special_message': '💕 Love is in the air! Enhanced gift bonuses!'
            },
            'Easter': {
                'date': (4, 1),  # Approximate, varies yearly
                'duration_days': 2,
                'bonuses': {'lottery': 1.5, 'luck': 1.3},
                'special_message': '🐰 Easter luck! Better lottery odds!'
            },
            'Halloween': {
                'date': (10, 31),
                'duration_days': 2,
                'bonuses': {'crime': 1.5, 'spooky': 1.8},
                'special_message': '🎃 Spooky season! Enhanced crime rewards!'
            },
            'Thanksgiving': {
                'date': (11, 25),  # Approximate 4th Thursday
                'duration_days': 1,
                'bonuses': {'daily': 1.8, 'gratitude': 1.5},
                'special_message': '🦃 Give thanks! Enhanced daily rewards!'
            },
            'Christmas': {
                'date': (12, 25),
                'duration_days': 5,
                'bonuses': {'gift': 2.0, 'daily': 1.8, 'xp': 1.5},
                'special_message': '🎄 Merry Christmas! Double gift bonuses!'
            }
        }
        
        # Special seasonal events
        self.seasonal_events = {
            'Spring Cleaning': {
                'season': 'Spring',
                'probability': 0.15,
                'duration_hours': 48,
                'effects': {'work': 1.3, 'property': 1.4},
                'description': 'Time to clean up and organize! Work and property bonuses active.'
            },
            'Summer Festival': {
                'season': 'Summer',
                'probability': 0.12,
                'duration_hours': 72,
                'effects': {'gambling': 1.5, 'social': 1.3},
                'description': 'Festival time! Enhanced gambling and social bonuses.'
            },
            'Harvest Moon': {
                'season': 'Fall',
                'probability': 0.10,
                'duration_hours': 24,
                'effects': {'mining': 2.0, 'trading': 1.4},
                'description': 'The harvest moon brings fortune! Double mining rewards.'
            },
            'Winter Solstice': {
                'season': 'Winter',
                'probability': 0.08,
                'duration_hours': 48,
                'effects': {'daily': 2.0, 'banking': 1.5},
                'description': 'Longest night brings reflection! Double daily bonuses.'
            }
        }
    
    def _load_seasonal_data(self) -> Dict[str, Any]:
        """Load seasonal data from file"""
        try:
            if os.path.exists(self.seasonal_file):
                with open(self.seasonal_file, 'r') as f:
                    return json.load(f)
            return {
                'current_season': None,
                'season_start': None,
                'active_events': {},
                'holiday_history': {},
                'seasonal_stats': {}
            }
        except (FileNotFoundError, json.JSONDecodeError):
            return {
                'current_season': None,
                'season_start': None,
                'active_events': {},
                'holiday_history': {},
                'seasonal_stats': {}
            }
    
    def _save_seasonal_data(self):
        """Save seasonal data to file"""
        try:
            os.makedirs(os.path.dirname(self.seasonal_file), exist_ok=True)
            with open(self.seasonal_file, 'w') as f:
                json.dump(self.current_season_data, f, indent=2)
        except Exception as e:
            print(f"Error saving seasonal data: {e}")
    
    def get_current_season(self) -> str:
        """Get the current season based on date"""
        current_month = datetime.now().month
        
        for season_name, season_data in self.seasons.items():
            if current_month in season_data['months']:
                return season_name
        
        return 'Spring'  # Fallback
    
    def check_season_change(self) -> Optional[str]:
        """Check if the season has changed and update accordingly"""
        current_season = self.get_current_season()
        stored_season = self.current_season_data.get('current_season')
        
        if current_season != stored_season:
            self._handle_season_change(stored_season, current_season)
            return current_season
        
        return None
    
    def _handle_season_change(self, old_season: Optional[str], new_season: str):
        """Handle season change logic"""
        self.current_season_data['current_season'] = new_season
        self.current_season_data['season_start'] = datetime.now().isoformat()
        
        # Clear old seasonal events
        self.current_season_data['active_events'] = {}
        
        # Update seasonal statistics
        if 'seasonal_stats' not in self.current_season_data:
            self.current_season_data['seasonal_stats'] = {}
        
        if old_season:
            if old_season not in self.current_season_data['seasonal_stats']:
                self.current_season_data['seasonal_stats'][old_season] = {
                    'times_experienced': 0,
                    'last_experienced': None
                }
            self.current_season_data['seasonal_stats'][old_season]['times_experienced'] += 1
            self.current_season_data['seasonal_stats'][old_season]['last_experienced'] = datetime.now().isoformat()
        
        self._save_seasonal_data()
        print(f"Season changed from {old_season} to {new_season}")
    
    def get_seasonal_bonus(self, activity: str, season: Optional[str] = None) -> float:
        """Get seasonal bonus multiplier for an activity"""
        if not season:
            season = self.get_current_season()
        
        if season not in self.seasons:
            return 1.0
        
        season_data = self.seasons[season]
        bonuses = season_data.get('bonuses', {})
        
        return bonuses.get(activity, 1.0)
    
    def is_holiday_active(self, holiday_name: Optional[str] = None) -> bool:
        """Check if a holiday is currently active"""
        current_date = datetime.now()
        current_month = current_date.month
        current_day = current_date.day
        
        if holiday_name:
            # Check specific holiday
            if holiday_name in self.holidays:
                holiday = self.holidays[holiday_name]
                holiday_month, holiday_day = holiday['date']
                duration = holiday.get('duration_days', 1)
                
                # Check if current date is within holiday period
                holiday_start = datetime(current_date.year, holiday_month, holiday_day)
                holiday_end = holiday_start + timedelta(days=duration)
                
                return holiday_start <= current_date <= holiday_end
        else:
            # Check all holidays
            for name, holiday in self.holidays.items():
                if self.is_holiday_active(name):
                    return True
        
        return False
    
    def get_active_holiday(self) -> Optional[Dict[str, Any]]:
        """Get currently active holiday information"""
        for name, holiday in self.holidays.items():
            if self.is_holiday_active(name):
                return {
                    'name': name,
                    'data': holiday,
                    'bonuses': holiday.get('bonuses', {}),
                    'message': holiday.get('special_message', '')
                }
        return None
    
    def get_holiday_bonus(self, activity: str) -> float:
        """Get holiday bonus multiplier for an activity"""
        active_holiday = self.get_active_holiday()
        if active_holiday:
            bonuses = active_holiday['data'].get('bonuses', {})
            return bonuses.get(activity, 1.0)
        return 1.0
    
    def get_combined_bonus(self, activity: str) -> float:
        """Get combined seasonal and holiday bonus"""
        seasonal_bonus = self.get_seasonal_bonus(activity)
        holiday_bonus = self.get_holiday_bonus(activity)
        
        # Combine bonuses (multiplicative)
        return seasonal_bonus * holiday_bonus
    
    def trigger_seasonal_event(self, event_name: str) -> bool:
        """Trigger a seasonal event"""
        if event_name not in self.seasonal_events:
            return False
        
        current_season = self.get_current_season()
        event_data = self.seasonal_events[event_name]
        
        # Check if event is appropriate for current season
        if event_data['season'] != current_season:
            return False
        
        # Check if event is already active
        if event_name in self.current_season_data.get('active_events', {}):
            return False
        
        # Activate event
        start_time = datetime.now()
        end_time = start_time + timedelta(hours=event_data['duration_hours'])
        
        if 'active_events' not in self.current_season_data:
            self.current_season_data['active_events'] = {}
        
        self.current_season_data['active_events'][event_name] = {
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'effects': event_data['effects'],
            'description': event_data['description']
        }
        
        self._save_seasonal_data()
        print(f"Triggered seasonal event: {event_name}")
        return True
    
    def check_random_seasonal_events(self):
        """Check for random seasonal events"""
        current_season = self.get_current_season()
        
        for event_name, event_data in self.seasonal_events.items():
            if event_data['season'] != current_season:
                continue
            
            if event_name in self.current_season_data.get('active_events', {}):
                continue
            
            import random
            if random.random() < event_data['probability']:
                self.trigger_seasonal_event(event_name)
                break  # Only trigger one event at a time
    
    def cleanup_expired_events(self):
        """Remove expired seasonal events"""
        current_time = datetime.now()
        active_events = self.current_season_data.get('active_events', {})
        expired_events = []
        
        for event_name, event_info in active_events.items():
            try:
                end_time = datetime.fromisoformat(event_info['end_time'])
                if current_time >= end_time:
                    expired_events.append(event_name)
            except ValueError:
                expired_events.append(event_name)  # Invalid timestamp
        
        for event_name in expired_events:
            del active_events[event_name]
            print(f"Seasonal event expired: {event_name}")
        
        if expired_events:
            self._save_seasonal_data()
    
    def get_seasonal_shop_items(self) -> List[Dict[str, Any]]:
        """Get seasonal shop items for current season"""
        current_season = self.get_current_season()
        season_data = self.seasons.get(current_season, {})
        special_items = season_data.get('special_items', [])
        
        items = []
        for item_name in special_items:
            items.append({
                'name': item_name,
                'price': self._calculate_seasonal_price(item_name),
                'description': f"Special {current_season} item",
                'emoji': season_data.get('emoji', '🎁'),
                'seasonal': True,
                'season': current_season
            })
        
        return items
    
    def _calculate_seasonal_price(self, item_name: str) -> int:
        """Calculate price for seasonal items"""
        base_prices = {
            'Spring Flowers': 150,
            'Gardening Tools': 300,
            'Fresh Start Package': 500,
            'Sunglasses': 200,
            'Beach Gear': 400,
            'Summer Vacation': 1000,
            'Autumn Leaves': 100,
            'Harvest Basket': 250,
            'Cozy Sweater': 350,
            'Winter Coat': 600,
            'Hot Chocolate': 50,
            'Holiday Decorations': 800
        }
        
        return base_prices.get(item_name, 200)
    
    def get_seasonal_jobs(self) -> List[Dict[str, Any]]:
        """Get seasonal jobs for current season"""
        current_season = self.get_current_season()
        season_data = self.seasons.get(current_season, {})
        special_jobs = season_data.get('special_jobs', [])
        
        jobs = []
        for job_name in special_jobs:
            jobs.append({
                'name': job_name,
                'pay_multiplier': 1.2 + (0.1 * len(special_jobs)),  # Better pay for seasonal jobs
                'description': f"Seasonal {current_season} occupation",
                'seasonal': True,
                'season': current_season,
                'requirements': f"Available during {current_season} season only"
            })
        
        return jobs
    
    def get_season_info(self, season_name: Optional[str] = None) -> Dict[str, Any]:
        """Get detailed information about a season"""
        if not season_name:
            season_name = self.get_current_season()
        
        if season_name not in self.seasons:
            return {}
        
        season_data = self.seasons[season_name].copy()
        
        # Add current status
        season_data['is_current'] = season_name == self.get_current_season()
        season_data['active_events'] = []
        
        # Add active events for this season
        for event_name, event_info in self.current_season_data.get('active_events', {}).items():
            if event_name in self.seasonal_events:
                event_data = self.seasonal_events[event_name]
                if event_data['season'] == season_name:
                    season_data['active_events'].append({
                        'name': event_name,
                        'description': event_info['description'],
                        'effects': event_info['effects'],
                        'end_time': event_info['end_time']
                    })
        
        return season_data
    
    def get_yearly_calendar(self) -> Dict[str, Any]:
        """Get a yearly calendar of seasons and holidays"""
        calendar = {
            'seasons': {},
            'holidays': {},
            'current_month': datetime.now().month,
            'current_season': self.get_current_season()
        }
        
        # Map seasons to months
        for season_name, season_data in self.seasons.items():
            for month in season_data['months']:
                calendar['seasons'][month] = {
                    'name': season_name,
                    'emoji': season_data['emoji'],
                    'description': season_data['description']
                }
        
        # Map holidays to months
        for holiday_name, holiday_data in self.holidays.items():
            month = holiday_data['date'][0]
            if month not in calendar['holidays']:
                calendar['holidays'][month] = []
            
            calendar['holidays'][month].append({
                'name': holiday_name,
                'date': holiday_data['date'],
                'duration': holiday_data.get('duration_days', 1),
                'message': holiday_data.get('special_message', ''),
                'is_active': self.is_holiday_active(holiday_name)
            })
        
        return calendar
    
    def get_seasonal_statistics(self) -> Dict[str, Any]:
        """Get seasonal usage statistics"""
        return {
            'current_season': self.get_current_season(),
            'season_start': self.current_season_data.get('season_start'),
            'seasonal_stats': self.current_season_data.get('seasonal_stats', {}),
            'active_events_count': len(self.current_season_data.get('active_events', {})),
            'holiday_history': self.current_season_data.get('holiday_history', {}),
            'total_seasons_tracked': len(self.current_season_data.get('seasonal_stats', {}))
        }


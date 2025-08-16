import json
import os
from datetime import datetime
from typing import Dict, Any, Optional

class DataManager:
    """Handles all data storage and retrieval operations"""
    
    DATA_DIR = "data"
    USERS_DIR = f"{DATA_DIR}/users"
    
    def __init__(self):
        """Initialize data manager and create necessary directories"""
        os.makedirs(self.DATA_DIR, exist_ok=True)
        os.makedirs(self.USERS_DIR, exist_ok=True)
        
        # Initialize default files if they don't exist
        self._initialize_default_files()
    
    def _initialize_default_files(self):
        """Create default data files if they don't exist"""
        default_files = {
            f"{self.DATA_DIR}/prices.json": {},
            f"{self.DATA_DIR}/settings.json": {
                "economy_multiplier": 1.0,
                "work_cooldown": 3600,
                "mine_cooldown": 7200,
                "daily_cooldown": 72000,
                "max_daily_bonus": 1000,
                "default_balance": 1000,
                "interest_rate": 0.02
            },
            f"{self.DATA_DIR}/channel_settings.json": {},
            f"{self.DATA_DIR}/jail_data.json": {},
            f"{self.DATA_DIR}/global_events.json": {},
            f"{self.DATA_DIR}/market_events.json": {}
        }
        
        for file_path, default_data in default_files.items():
            if not os.path.exists(file_path):
                try:
                    with open(file_path, 'w') as f:
                        json.dump(default_data, f, indent=2)
                except Exception as e:
                    print(f"Error creating default file {file_path}: {e}")
    
    def load_user_data(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Load user data from file"""
        try:
            user_file = f"{self.USERS_DIR}/{user_id}.json"
            if os.path.exists(user_file):
                with open(user_file, 'r') as f:
                    return json.load(f)
            return None
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"Error loading user data for {user_id}: {e}")
            return None
    
    def save_user_data(self, user_id: str, data: Dict[str, Any]) -> bool:
        """Save user data to file"""
        try:
            # Add last_updated timestamp
            data['last_updated'] = datetime.now().isoformat()
            
            user_file = f"{self.USERS_DIR}/{user_id}.json"
            with open(user_file, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving user data for {user_id}: {e}")
            return False
    
    def delete_user_data(self, user_id: str) -> bool:
        """Delete user data file"""
        try:
            user_file = f"{self.USERS_DIR}/{user_id}.json"
            if os.path.exists(user_file):
                os.remove(user_file)
                return True
            return False
        except Exception as e:
            print(f"Error deleting user data for {user_id}: {e}")
            return False
    
    def get_all_users(self) -> Dict[str, Dict[str, Any]]:
        """Get all user data"""
        users = {}
        try:
            if not os.path.exists(self.USERS_DIR):
                return users
                
            for filename in os.listdir(self.USERS_DIR):
                if filename.endswith('.json'):
                    user_id = filename[:-5]  # Remove .json extension
                    user_data = self.load_user_data(user_id)
                    if user_data:
                        users[user_id] = user_data
        except Exception as e:
            print(f"Error loading all users: {e}")
        
        return users
    
    def load_prices(self) -> Dict[str, Dict[str, Any]]:
        """Load cryptocurrency prices"""
        try:
            with open(f"{self.DATA_DIR}/prices.json", 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def save_prices(self, prices: Dict[str, Dict[str, Any]]) -> bool:
        """Save cryptocurrency prices"""
        try:
            with open(f"{self.DATA_DIR}/prices.json", 'w') as f:
                json.dump(prices, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving prices: {e}")
            return False
    
    def load_settings(self) -> Dict[str, Any]:
        """Load bot settings"""
        try:
            with open(f"{self.DATA_DIR}/settings.json", 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {
                "economy_multiplier": 1.0,
                "work_cooldown": 3600,
                "mine_cooldown": 7200,
                "daily_cooldown": 72000,
                "max_daily_bonus": 1000,
                "default_balance": 1000,
                "interest_rate": 0.02
            }
    
    def save_settings(self, settings: Dict[str, Any]) -> bool:
        """Save bot settings"""
        try:
            with open(f"{self.DATA_DIR}/settings.json", 'w') as f:
                json.dump(settings, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving settings: {e}")
            return False
    
    def load_global_events(self) -> Dict[str, Any]:
        """Load global events data"""
        try:
            with open(f"{self.DATA_DIR}/global_events.json", 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def save_global_events(self, events: Dict[str, Any]) -> bool:
        """Save global events data"""
        try:
            with open(f"{self.DATA_DIR}/global_events.json", 'w') as f:
                json.dump(events, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving global events: {e}")
            return False
    
    def get_user_count(self) -> int:
        """Get total number of users"""
        try:
            if not os.path.exists(self.USERS_DIR):
                return 0
            return len([f for f in os.listdir(self.USERS_DIR) if f.endswith('.json')])
        except Exception:
            return 0
    
    def backup_data(self, backup_dir: str) -> bool:
        """Create a backup of all data"""
        try:
            os.makedirs(backup_dir, exist_ok=True)
            
            # Backup all data files
            import shutil
            if os.path.exists(self.DATA_DIR):
                shutil.copytree(self.DATA_DIR, f"{backup_dir}/data", dirs_exist_ok=True)
            
            return True
        except Exception as e:
            print(f"Error creating backup: {e}")
            return False
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            stats = {
                "total_users": self.get_user_count(),
                "data_files": 0,
                "total_size": 0,
                "last_backup": None
            }
            
            # Count data files and calculate size
            if os.path.exists(self.DATA_DIR):
                for root, dirs, files in os.walk(self.DATA_DIR):
                    for file in files:
                        if file.endswith('.json'):
                            stats["data_files"] += 1
                            file_path = os.path.join(root, file)
                            stats["total_size"] += os.path.getsize(file_path)
            
            # Convert size to human readable format
            size_mb = stats["total_size"] / (1024 * 1024)
            stats["total_size_mb"] = round(size_mb, 2)
            
            return stats
        except Exception as e:
            print(f"Error getting database stats: {e}")
            return {}
    
    def cleanup_old_data(self, days: int = 365) -> int:
        """Clean up old inactive user data"""
        try:
            from datetime import datetime, timedelta
            cutoff_date = datetime.now() - timedelta(days=days)
            cleaned_count = 0
            
            all_users = self.get_all_users()
            for user_id, user_data in all_users.items():
                last_updated = user_data.get('last_updated')
                if last_updated:
                    try:
                        last_update_date = datetime.fromisoformat(last_updated)
                        if last_update_date < cutoff_date:
                            # Check if user has significant progress before deleting
                            balance = user_data.get('balance', 0)
                            level = user_data.get('level', 1)
                            total_earned = user_data.get('total_earned', 0)
                            
                            # Only delete if user has minimal progress
                            if balance < 5000 and level < 5 and total_earned < 10000:
                                if self.delete_user_data(user_id):
                                    cleaned_count += 1
                    except ValueError:
                        # Invalid date format, skip
                        continue
            
            return cleaned_count
        except Exception as e:
            print(f"Error cleaning up old data: {e}")
            return 0
    
    def export_user_data(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Export all data for a specific user (GDPR compliance)"""
        try:
            user_data = self.load_user_data(user_id)
            if not user_data:
                return None
            
            # Create comprehensive export
            export_data = {
                "user_id": user_id,
                "export_date": datetime.now().isoformat(),
                "account_data": user_data,
                "data_sources": [
                    "User profile data",
                    "Game statistics",
                    "Transaction history",
                    "Settings and preferences"
                ],
                "retention_policy": "Data is retained while account is active",
                "contact_info": "Use /support command for data requests"
            }
            
            return export_data
        except Exception as e:
            print(f"Error exporting user data for {user_id}: {e}")
            return None

from datetime import datetime, timedelta
from typing import Dict, Optional
import json
import os

class CooldownManager:
    """Manages command cooldowns for users"""
    
    def __init__(self):
        self.cooldowns_file = "data/cooldowns.json"
        self.cooldowns = self._load_cooldowns()
        
        # Default cooldown times (in seconds)
        self.default_cooldowns = {
            'work': 3600,        # 1 hour
            'mine': 7200,        # 2 hours
            'daily': 72000,      # 20 hours
            'rob': 3600,         # 1 hour
            'heist': 14400,      # 4 hours
            'lottery': 86400,    # 24 hours
            'gift': 300,         # 5 minutes
            'reputation': 86400, # 24 hours
            'vote': 43200        # 12 hours
        }
    
    def _load_cooldowns(self) -> Dict[str, Dict[str, str]]:
        """Load cooldowns from file"""
        try:
            if os.path.exists(self.cooldowns_file):
                with open(self.cooldowns_file, 'r') as f:
                    return json.load(f)
            return {}
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def _save_cooldowns(self):
        """Save cooldowns to file"""
        try:
            os.makedirs(os.path.dirname(self.cooldowns_file), exist_ok=True)
            with open(self.cooldowns_file, 'w') as f:
                json.dump(self.cooldowns, f, indent=2)
        except Exception as e:
            print(f"Error saving cooldowns: {e}")
    
    def set_cooldown(self, user_id: str, command: str, duration: Optional[int] = None):
        """Set a cooldown for a user and command"""
        if duration is None:
            duration = self.default_cooldowns.get(command, 3600)
        
        if user_id not in self.cooldowns:
            self.cooldowns[user_id] = {}
        
        end_time = datetime.now() + timedelta(seconds=duration)
        self.cooldowns[user_id][command] = end_time.isoformat()
        self._save_cooldowns()
    
    def is_on_cooldown(self, user_id: str, command: str) -> bool:
        """Check if a user is on cooldown for a command"""
        if user_id not in self.cooldowns:
            return False
        
        if command not in self.cooldowns[user_id]:
            return False
        
        try:
            end_time = datetime.fromisoformat(self.cooldowns[user_id][command])
            return datetime.now() < end_time
        except ValueError:
            # Invalid timestamp, remove it
            del self.cooldowns[user_id][command]
            self._save_cooldowns()
            return False
    
    def get_remaining_cooldown(self, user_id: str, command: str) -> Optional[timedelta]:
        """Get remaining cooldown time"""
        if not self.is_on_cooldown(user_id, command):
            return None
        
        try:
            end_time = datetime.fromisoformat(self.cooldowns[user_id][command])
            remaining = end_time - datetime.now()
            return remaining if remaining.total_seconds() > 0 else None
        except ValueError:
            return None
    
    def clear_cooldown(self, user_id: str, command: str):
        """Clear a specific cooldown"""
        if user_id in self.cooldowns and command in self.cooldowns[user_id]:
            del self.cooldowns[user_id][command]
            self._save_cooldowns()
    
    def clear_all_cooldowns(self, user_id: str):
        """Clear all cooldowns for a user"""
        if user_id in self.cooldowns:
            del self.cooldowns[user_id]
            self._save_cooldowns()
    
    def get_user_cooldowns(self, user_id: str) -> Dict[str, str]:
        """Get all active cooldowns for a user"""
        if user_id not in self.cooldowns:
            return {}
        
        active_cooldowns = {}
        current_time = datetime.now()
        
        for command, end_time_str in self.cooldowns[user_id].items():
            try:
                end_time = datetime.fromisoformat(end_time_str)
                if end_time > current_time:
                    remaining = end_time - current_time
                    hours = remaining.seconds // 3600
                    minutes = (remaining.seconds % 3600) // 60
                    seconds = remaining.seconds % 60
                    
                    if remaining.days > 0:
                        time_str = f"{remaining.days}d {hours}h {minutes}m"
                    elif hours > 0:
                        time_str = f"{hours}h {minutes}m"
                    elif minutes > 0:
                        time_str = f"{minutes}m {seconds}s"
                    else:
                        time_str = f"{seconds}s"
                    
                    active_cooldowns[command] = time_str
                else:
                    # Cooldown expired, remove it
                    del self.cooldowns[user_id][command]
            except ValueError:
                # Invalid timestamp, remove it
                del self.cooldowns[user_id][command]
        
        # Save changes if any cooldowns were removed
        if len(active_cooldowns) != len(self.cooldowns.get(user_id, {})):
            self._save_cooldowns()
        
        return active_cooldowns
    
    def cleanup_expired_cooldowns(self):
        """Remove all expired cooldowns"""
        current_time = datetime.now()
        users_to_remove = []
        
        for user_id, user_cooldowns in self.cooldowns.items():
            commands_to_remove = []
            
            for command, end_time_str in user_cooldowns.items():
                try:
                    end_time = datetime.fromisoformat(end_time_str)
                    if end_time <= current_time:
                        commands_to_remove.append(command)
                except ValueError:
                    commands_to_remove.append(command)
            
            # Remove expired cooldowns
            for command in commands_to_remove:
                del user_cooldowns[command]
            
            # If user has no more cooldowns, mark for removal
            if not user_cooldowns:
                users_to_remove.append(user_id)
        
        # Remove users with no cooldowns
        for user_id in users_to_remove:
            del self.cooldowns[user_id]
        
        # Save changes
        if users_to_remove or any(user_cooldowns for user_cooldowns in self.cooldowns.values()):
            self._save_cooldowns()
    
    def set_custom_cooldown(self, user_id: str, command: str, hours: int = 0, minutes: int = 0, seconds: int = 0):
        """Set a custom cooldown duration"""
        total_seconds = hours * 3600 + minutes * 60 + seconds
        self.set_cooldown(user_id, command, total_seconds)
    
    def get_cooldown_info(self, command: str) -> Dict[str, any]:
        """Get information about a command's cooldown"""
        default_duration = self.default_cooldowns.get(command, 3600)
        
        # Convert to human readable format
        hours = default_duration // 3600
        minutes = (default_duration % 3600) // 60
        seconds = default_duration % 60
        
        duration_str = ""
        if hours > 0:
            duration_str += f"{hours}h "
        if minutes > 0:
            duration_str += f"{minutes}m "
        if seconds > 0 or not duration_str:
            duration_str += f"{seconds}s"
        
        return {
            'command': command,
            'duration_seconds': default_duration,
            'duration_formatted': duration_str.strip(),
            'exists': command in self.default_cooldowns
        }
    
    def reduce_cooldown(self, user_id: str, command: str, reduction_seconds: int):
        """Reduce a cooldown by a certain amount"""
        if not self.is_on_cooldown(user_id, command):
            return False
        
        try:
            current_end_time = datetime.fromisoformat(self.cooldowns[user_id][command])
            new_end_time = current_end_time - timedelta(seconds=reduction_seconds)
            
            # If the new end time is in the past, remove the cooldown
            if new_end_time <= datetime.now():
                self.clear_cooldown(user_id, command)
            else:
                self.cooldowns[user_id][command] = new_end_time.isoformat()
                self._save_cooldowns()
            
            return True
        except (ValueError, KeyError):
            return False
    
    def get_statistics(self) -> Dict[str, any]:
        """Get cooldown statistics"""
        total_users = len(self.cooldowns)
        total_cooldowns = sum(len(user_cooldowns) for user_cooldowns in self.cooldowns.values())
        
        command_counts = {}
        for user_cooldowns in self.cooldowns.values():
            for command in user_cooldowns.keys():
                command_counts[command] = command_counts.get(command, 0) + 1
        
        return {
            'total_users_with_cooldowns': total_users,
            'total_active_cooldowns': total_cooldowns,
            'cooldowns_by_command': command_counts,
            'available_commands': list(self.default_cooldowns.keys())
        }

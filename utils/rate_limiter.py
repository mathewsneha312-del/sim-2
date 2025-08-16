import time
import json
import os
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple

class RateLimiter:
    """Advanced rate limiting system for bot commands"""
    
    def __init__(self):
        self.rate_limits_file = "data/rate_limits.json"
        self.user_requests = defaultdict(lambda: defaultdict(deque))
        self.global_requests = defaultdict(deque)
        
        # Rate limit configurations (requests per time window)
        self.rate_limits = {
            'global': {
                'requests': 100,
                'window': 60,  # 100 requests per minute globally
                'burst': 150   # Burst allowance
            },
            'user_general': {
                'requests': 30,
                'window': 60,  # 30 requests per minute per user
                'burst': 45
            },
            'user_economy': {
                'requests': 10,
                'window': 60,  # 10 economy commands per minute
                'burst': 15
            },
            'user_gambling': {
                'requests': 5,
                'window': 60,  # 5 gambling commands per minute
                'burst': 8
            },
            'user_admin': {
                'requests': 20,
                'window': 60,  # 20 admin commands per minute
                'burst': 30
            }
        }
        
        # Command categories for different rate limits
        self.command_categories = {
            'economy': ['work', 'mine', 'daily', 'shop', 'buy', 'sell_crypto', 'buy_crypto'],
            'gambling': ['blackjack', 'slots', 'coinflip', 'lottery'],
            'admin': ['admin_add_money', 'admin_set_price', 'admin_market_crash', 'admin_backup_data'],
            'social': ['marry', 'gift', 'reputation'],
            'general': []  # Default category
        }
        
        # Load persistent rate limit data
        self._load_rate_limit_data()
    
    def _load_rate_limit_data(self):
        """Load persistent rate limit violations"""
        try:
            if os.path.exists(self.rate_limits_file):
                with open(self.rate_limits_file, 'r') as f:
                    data = json.load(f)
                    # Load any persistent bans or violations
                    self.violations = data.get('violations', {})
                    self.temporary_bans = data.get('temporary_bans', {})
            else:
                self.violations = {}
                self.temporary_bans = {}
        except (FileNotFoundError, json.JSONDecodeError):
            self.violations = {}
            self.temporary_bans = {}
    
    def _save_rate_limit_data(self):
        """Save persistent rate limit data"""
        try:
            os.makedirs(os.path.dirname(self.rate_limits_file), exist_ok=True)
            with open(self.rate_limits_file, 'w') as f:
                json.dump({
                    'violations': self.violations,
                    'temporary_bans': self.temporary_bans
                }, f, indent=2)
        except Exception as e:
            print(f"Error saving rate limit data: {e}")
    
    def _get_command_category(self, command: str) -> str:
        """Get the category for a command"""
        for category, commands in self.command_categories.items():
            if command in commands:
                return category
        return 'general'
    
    def _cleanup_old_requests(self, request_queue: deque, window: int):
        """Remove old requests outside the time window"""
        current_time = time.time()
        while request_queue and current_time - request_queue[0] > window:
            request_queue.popleft()
    
    def check_rate_limit(self, user_id: str, command: str, guild_id: str = None) -> Tuple[bool, Optional[str]]:
        """
        Check if a user is rate limited for a command
        Returns (allowed, reason_if_denied)
        """
        current_time = time.time()
        
        # Check if user is temporarily banned
        if self._is_temporarily_banned(user_id):
            ban_end = self.temporary_bans.get(user_id, {}).get('end_time', 0)
            remaining = max(0, ban_end - current_time)
            return False, f"Temporarily banned for {remaining:.0f} seconds due to rate limit violations"
        
        # Check global rate limit
        global_key = guild_id or 'global'
        self._cleanup_old_requests(self.global_requests[global_key], self.rate_limits['global']['window'])
        
        if len(self.global_requests[global_key]) >= self.rate_limits['global']['requests']:
            return False, "Global rate limit exceeded. Please try again later."
        
        # Check user-specific rate limits
        category = self._get_command_category(command)
        rate_key = f"user_{category}"
        
        if rate_key not in self.rate_limits:
            rate_key = 'user_general'
        
        user_queue = self.user_requests[user_id][rate_key]
        self._cleanup_old_requests(user_queue, self.rate_limits[rate_key]['window'])
        
        if len(user_queue) >= self.rate_limits[rate_key]['requests']:
            # Check if burst limit is exceeded
            if len(user_queue) >= self.rate_limits[rate_key]['burst']:
                self._record_violation(user_id, command, category)
                return False, f"Rate limit exceeded for {category} commands. Please slow down."
            else:
                return False, f"Rate limit exceeded for {category} commands. Burst limit available."
        
        return True, None
    
    def record_request(self, user_id: str, command: str, guild_id: str = None):
        """Record a successful request"""
        current_time = time.time()
        
        # Record global request
        global_key = guild_id or 'global'
        self.global_requests[global_key].append(current_time)
        
        # Record user request
        category = self._get_command_category(command)
        rate_key = f"user_{category}"
        
        if rate_key not in self.rate_limits:
            rate_key = 'user_general'
        
        self.user_requests[user_id][rate_key].append(current_time)
    
    def _record_violation(self, user_id: str, command: str, category: str):
        """Record a rate limit violation"""
        current_time = time.time()
        
        if user_id not in self.violations:
            self.violations[user_id] = []
        
        self.violations[user_id].append({
            'command': command,
            'category': category,
            'timestamp': current_time,
            'date': datetime.now().isoformat()
        })
        
        # Check if user should be temporarily banned
        recent_violations = [v for v in self.violations[user_id] 
                           if current_time - v['timestamp'] < 300]  # 5 minutes
        
        if len(recent_violations) >= 5:  # 5 violations in 5 minutes
            self._apply_temporary_ban(user_id, 300)  # 5 minute ban
        elif len(recent_violations) >= 10:  # 10 violations in 5 minutes
            self._apply_temporary_ban(user_id, 900)  # 15 minute ban
        
        self._save_rate_limit_data()
    
    def _apply_temporary_ban(self, user_id: str, duration: int):
        """Apply a temporary ban to a user"""
        current_time = time.time()
        self.temporary_bans[user_id] = {
            'start_time': current_time,
            'end_time': current_time + duration,
            'duration': duration,
            'reason': 'Excessive rate limit violations'
        }
        print(f"Applied temporary ban to user {user_id} for {duration} seconds")
    
    def _is_temporarily_banned(self, user_id: str) -> bool:
        """Check if a user is currently banned"""
        if user_id not in self.temporary_bans:
            return False
        
        current_time = time.time()
        ban_end = self.temporary_bans[user_id]['end_time']
        
        if current_time >= ban_end:
            del self.temporary_bans[user_id]
            self._save_rate_limit_data()
            return False
        
        return True
    
    def get_rate_limit_info(self, user_id: str, command: str = None) -> Dict[str, any]:
        """Get rate limit information for a user"""
        current_time = time.time()
        info = {
            'user_id': user_id,
            'is_banned': self._is_temporarily_banned(user_id),
            'ban_info': None,
            'current_usage': {},
            'violations_count': len(self.violations.get(user_id, []))
        }
        
        # Ban information
        if info['is_banned']:
            ban_data = self.temporary_bans[user_id]
            remaining = max(0, ban_data['end_time'] - current_time)
            info['ban_info'] = {
                'remaining_seconds': remaining,
                'reason': ban_data['reason']
            }
        
        # Current usage for each category
        for category in ['general', 'economy', 'gambling', 'admin']:
            rate_key = f"user_{category}"
            if rate_key in self.rate_limits:
                user_queue = self.user_requests[user_id][rate_key]
                self._cleanup_old_requests(user_queue, self.rate_limits[rate_key]['window'])
                
                info['current_usage'][category] = {
                    'requests_used': len(user_queue),
                    'requests_limit': self.rate_limits[rate_key]['requests'],
                    'window_seconds': self.rate_limits[rate_key]['window'],
                    'burst_limit': self.rate_limits[rate_key]['burst']
                }
        
        return info
    
    def clear_user_violations(self, user_id: str) -> bool:
        """Clear all violations for a user (admin command)"""
        try:
            if user_id in self.violations:
                del self.violations[user_id]
            if user_id in self.temporary_bans:
                del self.temporary_bans[user_id]
            self._save_rate_limit_data()
            return True
        except Exception as e:
            print(f"Error clearing violations for {user_id}: {e}")
            return False
    
    def adjust_rate_limits(self, category: str, requests: int, window: int, burst: int = None) -> bool:
        """Adjust rate limits for a category (admin command)"""
        try:
            if category in self.rate_limits:
                self.rate_limits[category]['requests'] = requests
                self.rate_limits[category]['window'] = window
                if burst:
                    self.rate_limits[category]['burst'] = burst
                return True
            return False
        except Exception as e:
            print(f"Error adjusting rate limits: {e}")
            return False
    
    def get_global_stats(self) -> Dict[str, any]:
        """Get global rate limiting statistics"""
        current_time = time.time()
        
        # Count active requests in each category
        active_requests = {}
        for category, limits in self.rate_limits.items():
            if category.startswith('user_'):
                cat_name = category.replace('user_', '')
                active_requests[cat_name] = 0
                
                for user_queues in self.user_requests.values():
                    if category in user_queues:
                        queue = user_queues[category]
                        self._cleanup_old_requests(queue, limits['window'])
                        active_requests[cat_name] += len(queue)
        
        # Count violations and bans
        total_violations = sum(len(viols) for viols in self.violations.values())
        active_bans = sum(1 for ban in self.temporary_bans.values() 
                         if ban['end_time'] > current_time)
        
        return {
            'total_users_tracked': len(self.user_requests),
            'active_requests_by_category': active_requests,
            'total_violations': total_violations,
            'active_temporary_bans': active_bans,
            'rate_limit_config': self.rate_limits
        }
    
    def cleanup_old_data(self, days: int = 7):
        """Clean up old violation and request data"""
        current_time = time.time()
        cutoff_time = current_time - (days * 24 * 3600)
        
        # Clean up old violations
        for user_id in list(self.violations.keys()):
            self.violations[user_id] = [
                v for v in self.violations[user_id] 
                if v['timestamp'] > cutoff_time
            ]
            if not self.violations[user_id]:
                del self.violations[user_id]
        
        # Clean up expired bans
        for user_id in list(self.temporary_bans.keys()):
            if self.temporary_bans[user_id]['end_time'] < current_time:
                del self.temporary_bans[user_id]
        
        # Clean up old request queues
        for user_queues in self.user_requests.values():
            for queue in user_queues.values():
                self._cleanup_old_requests(queue, 3600)  # Keep 1 hour of data
        
        self._save_rate_limit_data()
        print(f"Cleaned up rate limit data older than {days} days")
    
    def is_command_allowed(self, user_id: str, command: str, guild_id: str = None) -> bool:
        """Simple check if a command is allowed (convenience method)"""
        allowed, _ = self.check_rate_limit(user_id, command, guild_id)
        return allowed
    
    def get_user_cooldown_status(self, user_id: str) -> Dict[str, any]:
        """Get detailed cooldown status for a user"""
        current_time = time.time()
        status = {
            'banned': self._is_temporarily_banned(user_id),
            'categories': {}
        }
        
        for category in ['general', 'economy', 'gambling', 'admin']:
            rate_key = f"user_{category}"
            if rate_key in self.rate_limits:
                user_queue = self.user_requests[user_id][rate_key]
                self._cleanup_old_requests(user_queue, self.rate_limits[rate_key]['window'])
                
                usage_percent = (len(user_queue) / self.rate_limits[rate_key]['requests']) * 100
                
                status['categories'][category] = {
                    'usage_percent': min(100, usage_percent),
                    'requests_remaining': max(0, self.rate_limits[rate_key]['requests'] - len(user_queue)),
                    'window_reset_seconds': self.rate_limits[rate_key]['window'],
                    'status': 'limited' if len(user_queue) >= self.rate_limits[rate_key]['requests'] else 'available'
                }
        
        return status


import jwt
import json
import os
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from functools import wraps
from flask import request, jsonify, g

class AuthManager:
    """Handles API authentication and authorization"""
    
    def __init__(self):
        self.api_keys_file = "data/api_keys.json"
        self.secret_key = os.getenv('JWT_SECRET_KEY', 'simcoin-jwt-secret-change-me')
        self.api_keys = self._load_api_keys()
        
        # Permission levels
        self.permission_levels = {
            'read': ['GET'],
            'write': ['GET', 'POST', 'PUT'],
            'admin': ['GET', 'POST', 'PUT', 'DELETE']
        }
    
    def _load_api_keys(self) -> Dict[str, Dict]:
        """Load API keys from file"""
        try:
            if os.path.exists(self.api_keys_file):
                with open(self.api_keys_file, 'r') as f:
                    return json.load(f)
            return {}
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def _save_api_keys(self):
        """Save API keys to file"""
        try:
            os.makedirs(os.path.dirname(self.api_keys_file), exist_ok=True)
            with open(self.api_keys_file, 'w') as f:
                json.dump(self.api_keys, f, indent=2)
        except Exception as e:
            print(f"Error saving API keys: {e}")
    
    def generate_api_key(self, user_id: str, permission_level: str = 'read', 
                        expires_days: int = 365, description: str = '') -> str:
        """Generate a new API key"""
        # Generate random API key
        api_key = f"sc_{secrets.token_urlsafe(32)}"
        
        # Calculate expiration
        expires_at = datetime.now() + timedelta(days=expires_days)
        
        # Store key information
        key_data = {
            'user_id': user_id,
            'permission_level': permission_level,
            'created_at': datetime.now().isoformat(),
            'expires_at': expires_at.isoformat(),
            'description': description,
            'last_used': None,
            'usage_count': 0,
            'active': True
        }
        
        self.api_keys[api_key] = key_data
        self._save_api_keys()
        
        print(f"Generated API key for user {user_id} with {permission_level} permissions")
        return api_key
    
    def validate_api_key(self, api_key: str) -> Optional[Dict]:
        """Validate an API key and return key info"""
        if not api_key or api_key not in self.api_keys:
            return None
        
        key_data = self.api_keys[api_key]
        
        # Check if key is active
        if not key_data.get('active', True):
            return None
        
        # Check expiration
        try:
            expires_at = datetime.fromisoformat(key_data['expires_at'])
            if datetime.now() > expires_at:
                key_data['active'] = False
                self._save_api_keys()
                return None
        except ValueError:
            return None
        
        # Update usage statistics
        key_data['last_used'] = datetime.now().isoformat()
        key_data['usage_count'] = key_data.get('usage_count', 0) + 1
        self._save_api_keys()
        
        return key_data
    
    def revoke_api_key(self, api_key: str) -> bool:
        """Revoke an API key"""
        if api_key in self.api_keys:
            self.api_keys[api_key]['active'] = False
            self.api_keys[api_key]['revoked_at'] = datetime.now().isoformat()
            self._save_api_keys()
            return True
        return False
    
    def check_permission(self, key_data: Dict, method: str, endpoint: str = '') -> bool:
        """Check if API key has permission for the requested operation"""
        permission_level = key_data.get('permission_level', 'read')
        allowed_methods = self.permission_levels.get(permission_level, [])
        
        # Check method permission
        if method not in allowed_methods:
            return False
        
        # Additional endpoint-specific checks
        if endpoint.startswith('/admin') and permission_level != 'admin':
            return False
        
        return True
    
    def get_user_api_keys(self, user_id: str) -> List[Dict]:
        """Get all API keys for a user"""
        user_keys = []
        for api_key, key_data in self.api_keys.items():
            if key_data.get('user_id') == user_id:
                # Don't include the actual key in response
                safe_key_data = key_data.copy()
                safe_key_data['api_key'] = f"{api_key[:8]}...{api_key[-4:]}"
                user_keys.append(safe_key_data)
        
        return user_keys
    
    def cleanup_expired_keys(self):
        """Remove expired API keys"""
        current_time = datetime.now()
        expired_keys = []
        
        for api_key, key_data in self.api_keys.items():
            try:
                expires_at = datetime.fromisoformat(key_data['expires_at'])
                if current_time > expires_at:
                    expired_keys.append(api_key)
            except ValueError:
                expired_keys.append(api_key)
        
        for api_key in expired_keys:
            del self.api_keys[api_key]
        
        if expired_keys:
            self._save_api_keys()
            print(f"Cleaned up {len(expired_keys)} expired API keys")
    
    def get_api_stats(self) -> Dict:
        """Get API usage statistics"""
        active_keys = sum(1 for key_data in self.api_keys.values() if key_data.get('active', True))
        total_usage = sum(key_data.get('usage_count', 0) for key_data in self.api_keys.values())
        
        permission_counts = {}
        for key_data in self.api_keys.values():
            if key_data.get('active', True):
                level = key_data.get('permission_level', 'read')
                permission_counts[level] = permission_counts.get(level, 0) + 1
        
        return {
            'total_keys': len(self.api_keys),
            'active_keys': active_keys,
            'total_usage': total_usage,
            'permission_distribution': permission_counts
        }

def require_api_key(permission_level: str = 'read'):
    """Decorator to require API key authentication"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get API key from header
            api_key = request.headers.get('X-API-Key')
            
            if not api_key:
                return jsonify({
                    'error': 'Missing API Key',
                    'message': 'X-API-Key header is required',
                    'status_code': 401
                }), 401
            
            # Validate API key
            auth_manager = getattr(g, 'auth_manager', None)
            if not auth_manager:
                return jsonify({
                    'error': 'Authentication Error',
                    'message': 'Authentication system unavailable',
                    'status_code': 500
                }), 500
            
            key_data = auth_manager.validate_api_key(api_key)
            if not key_data:
                return jsonify({
                    'error': 'Invalid API Key',
                    'message': 'The provided API key is invalid or expired',
                    'status_code': 401
                }), 401
            
            # Check permissions
            if not auth_manager.check_permission(key_data, request.method, request.path):
                return jsonify({
                    'error': 'Insufficient Permissions',
                    'message': f'This API key does not have {permission_level} permissions',
                    'status_code': 403
                }), 403
            
            # Store key data in request context
            g.api_key_data = key_data
            g.user_id = key_data.get('user_id')
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def require_admin():
    """Decorator to require admin permissions"""
    return require_api_key('admin')

def create_jwt_token(user_id: str, permission_level: str = 'read', expires_hours: int = 24) -> str:
    """Create a JWT token for temporary authentication"""
    payload = {
        'user_id': user_id,
        'permission_level': permission_level,
        'exp': datetime.utcnow() + timedelta(hours=expires_hours),
        'iat': datetime.utcnow(),
        'iss': 'simcoin-api'
    }
    
    secret_key = os.getenv('JWT_SECRET_KEY', 'simcoin-jwt-secret-change-me')
    return jwt.encode(payload, secret_key, algorithm='HS256')

def validate_jwt_token(token: str) -> Optional[Dict]:
    """Validate a JWT token"""
    try:
        secret_key = os.getenv('JWT_SECRET_KEY', 'simcoin-jwt-secret-change-me')
        payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def hash_api_key(api_key: str) -> str:
    """Hash an API key for secure storage"""
    return hashlib.sha256(api_key.encode()).hexdigest()

def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token"""
    return secrets.token_urlsafe(length)


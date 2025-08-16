import threading
import asyncio
from flask import Flask, jsonify, request, g
from flask_cors import CORS
import json
import os
from datetime import datetime
from functools import wraps
from utils.data_manager import DataManager
from api.auth import AuthManager
from api.routes import register_routes

class SimCoinAPIServer:
    """REST API server for SimCoin bot external integrations"""
    
    def __init__(self, host='0.0.0.0', port=5000):
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = os.getenv('API_SECRET_KEY', 'simcoin-api-secret-key-change-me')
        
        # Enable CORS for all routes
        CORS(self.app, origins=['*'])
        
        self.host = host
        self.port = port
        self.data_manager = DataManager()
        self.auth_manager = AuthManager()
        
        # Configure JSON encoder for datetime objects
        self.app.json.ensure_ascii = False
        
        # Register error handlers
        self._register_error_handlers()
        
        # Register middleware
        self._register_middleware()
        
        # Register routes
        register_routes(self.app, self.data_manager, self.auth_manager)
    
    def _register_error_handlers(self):
        """Register global error handlers"""
        
        @self.app.errorhandler(400)
        def bad_request(error):
            return jsonify({
                'error': 'Bad Request',
                'message': 'The request was invalid or cannot be served',
                'status_code': 400,
                'timestamp': datetime.now().isoformat()
            }), 400
        
        @self.app.errorhandler(401)
        def unauthorized(error):
            return jsonify({
                'error': 'Unauthorized',
                'message': 'Valid API key required',
                'status_code': 401,
                'timestamp': datetime.now().isoformat()
            }), 401
        
        @self.app.errorhandler(403)
        def forbidden(error):
            return jsonify({
                'error': 'Forbidden',
                'message': 'Insufficient permissions for this operation',
                'status_code': 403,
                'timestamp': datetime.now().isoformat()
            }), 403
        
        @self.app.errorhandler(404)
        def not_found(error):
            return jsonify({
                'error': 'Not Found',
                'message': 'The requested resource was not found',
                'status_code': 404,
                'timestamp': datetime.now().isoformat()
            }), 404
        
        @self.app.errorhandler(429)
        def rate_limit_exceeded(error):
            return jsonify({
                'error': 'Rate Limit Exceeded',
                'message': 'Too many requests. Please try again later',
                'status_code': 429,
                'timestamp': datetime.now().isoformat()
            }), 429
        
        @self.app.errorhandler(500)
        def internal_error(error):
            return jsonify({
                'error': 'Internal Server Error',
                'message': 'An unexpected error occurred',
                'status_code': 500,
                'timestamp': datetime.now().isoformat()
            }), 500
    
    def _register_middleware(self):
        """Register middleware functions"""
        
        @self.app.before_request
        def before_request():
            """Set up request context"""
            g.request_start_time = datetime.now()
            g.data_manager = self.data_manager
            g.auth_manager = self.auth_manager
        
        @self.app.after_request
        def after_request(response):
            """Process response before sending"""
            # Add CORS headers
            response.headers.add('Access-Control-Allow-Origin', '*')
            response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,X-API-Key')
            response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
            
            # Add API version header
            response.headers.add('X-API-Version', '1.0')
            response.headers.add('X-Bot-Version', '2.5')
            
            # Add timing header
            if hasattr(g, 'request_start_time'):
                duration = (datetime.now() - g.request_start_time).total_seconds()
                response.headers.add('X-Response-Time', f"{duration:.3f}s")
            
            return response
        
        @self.app.route('/health', methods=['GET'])
        def health_check():
            """Health check endpoint"""
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'version': '1.0',
                'bot_version': '2.5',
                'services': {
                    'database': 'online',
                    'auth': 'online',
                    'api': 'online'
                }
            })
        
        @self.app.route('/', methods=['GET'])
        def api_documentation():
            """API documentation endpoint"""
            return jsonify({
                'name': 'SimCoin Bot API',
                'version': '1.0',
                'description': 'REST API for SimCoin Discord bot',
                'documentation': {
                    'base_url': f'http://{self.host}:{self.port}',
                    'authentication': 'API Key required in X-API-Key header',
                    'endpoints': {
                        'GET /': 'API documentation',
                        'GET /health': 'Health check',
                        'GET /api/v1/users/{user_id}': 'Get user profile',
                        'GET /api/v1/market': 'Get market data',
                        'GET /api/v1/leaderboard': 'Get leaderboard',
                        'POST /api/v1/auth/generate-key': 'Generate API key (admin)',
                        'GET /api/v1/stats': 'Get bot statistics'
                    }
                },
                'timestamp': datetime.now().isoformat()
            })
    
    def run(self):
        """Run the Flask server"""
        try:
            print(f"🌐 Starting SimCoin API Server on {self.host}:{self.port}")
            self.app.run(
                host=self.host,
                port=self.port,
                debug=False,
                threaded=True,
                use_reloader=False
            )
        except Exception as e:
            print(f"❌ Failed to start API server: {e}")

def start_api_server_thread(host='0.0.0.0', port=5000):
    """Start API server in a separate thread"""
    def run_server():
        try:
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Start the server
            server = SimCoinAPIServer(host, port)
            server.run()
        except Exception as e:
            print(f"❌ API server thread error: {e}")
    
    # Start server in daemon thread
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    return server_thread

def create_app():
    """Factory function to create Flask app"""
    server = SimCoinAPIServer()
    return server.app

# For WSGI deployment
app = create_app()

if __name__ == '__main__':
    # Development server
    server = SimCoinAPIServer()
    server.run()


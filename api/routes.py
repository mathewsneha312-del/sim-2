from flask import jsonify, request, g
from datetime import datetime
import json
from api.auth import require_api_key, require_admin

def register_routes(app, data_manager, auth_manager):
    """Register all API routes"""
    
    @app.route('/api/v1/users/<user_id>', methods=['GET'])
    @require_api_key('read')
    def get_user_profile(user_id):
        """Get user profile information"""
        try:
            user_data = data_manager.load_user_data(user_id)
            
            if not user_data:
                return jsonify({
                    'error': 'User Not Found',
                    'message': f'User {user_id} does not exist',
                    'status_code': 404
                }), 404
            
            # Remove sensitive information
            safe_user_data = {
                'user_id': user_id,
                'balance': user_data.get('balance', 0),
                'bank': user_data.get('bank', 0),
                'level': user_data.get('level', 1),
                'xp': user_data.get('xp', 0),
                'reputation': user_data.get('reputation', 0),
                'total_earned': user_data.get('total_earned', 0),
                'total_spent': user_data.get('total_spent', 0),
                'created_at': user_data.get('created_at'),
                'last_updated': user_data.get('last_updated')
            }
            
            # Calculate portfolio value
            portfolio = user_data.get('portfolio', {})
            if portfolio:
                prices = data_manager.load_prices()
                portfolio_value = 0
                for coin, amount in portfolio.items():
                    if coin in prices:
                        portfolio_value += amount * prices[coin].get('price', 0)
                safe_user_data['portfolio_value'] = portfolio_value
                safe_user_data['portfolio'] = portfolio
            
            # Calculate total wealth
            total_wealth = (safe_user_data['balance'] + 
                          safe_user_data['bank'] + 
                          safe_user_data.get('portfolio_value', 0))
            safe_user_data['total_wealth'] = total_wealth
            
            return jsonify({
                'success': True,
                'data': safe_user_data,
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            return jsonify({
                'error': 'Internal Error',
                'message': str(e),
                'status_code': 500
            }), 500
    
    @app.route('/api/v1/market', methods=['GET'])
    @require_api_key('read')
    def get_market_data():
        """Get cryptocurrency market data"""
        try:
            prices = data_manager.load_prices()
            
            if not prices:
                return jsonify({
                    'error': 'Market Data Unavailable',
                    'message': 'No market data currently available',
                    'status_code': 503
                }), 503
            
            # Format market data
            market_data = []
            total_market_cap = 0
            
            for coin_name, coin_info in prices.items():
                coin_data = {
                    'name': coin_name,
                    'symbol': coin_info.get('symbol', coin_name[:4].upper()),
                    'price': coin_info.get('price', 0),
                    'price_change': coin_info.get('price_change', 0),
                    'volume': coin_info.get('volume', 0),
                    'market_cap': coin_info.get('market_cap', 0),
                    'last_update': coin_info.get('last_update'),
                    'trend': coin_info.get('trend', 'neutral')
                }
                market_data.append(coin_data)
                total_market_cap += coin_data['market_cap']
            
            # Sort by market cap
            market_data.sort(key=lambda x: x['market_cap'], reverse=True)
            
            # Market summary
            gaining_coins = sum(1 for coin in market_data if coin['price_change'] > 0)
            losing_coins = sum(1 for coin in market_data if coin['price_change'] < 0)
            
            return jsonify({
                'success': True,
                'data': {
                    'coins': market_data,
                    'summary': {
                        'total_coins': len(market_data),
                        'total_market_cap': total_market_cap,
                        'gaining_coins': gaining_coins,
                        'losing_coins': losing_coins,
                        'neutral_coins': len(market_data) - gaining_coins - losing_coins
                    }
                },
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            return jsonify({
                'error': 'Internal Error',
                'message': str(e),
                'status_code': 500
            }), 500
    
    @app.route('/api/v1/leaderboard', methods=['GET'])
    @require_api_key('read')
    def get_leaderboard():
        """Get user leaderboard"""
        try:
            all_users = data_manager.get_all_users()
            prices = data_manager.load_prices()
            
            # Calculate wealth for each user
            user_wealth = []
            for user_id, user_data in all_users.items():
                balance = user_data.get('balance', 0)
                bank = user_data.get('bank', 0)
                
                # Calculate portfolio value
                portfolio_value = 0
                portfolio = user_data.get('portfolio', {})
                for coin, amount in portfolio.items():
                    if coin in prices:
                        portfolio_value += amount * prices[coin].get('price', 0)
                
                total_wealth = balance + bank + portfolio_value
                
                user_wealth.append({
                    'user_id': user_id,
                    'total_wealth': total_wealth,
                    'balance': balance,
                    'bank': bank,
                    'portfolio_value': portfolio_value,
                    'level': user_data.get('level', 1),
                    'reputation': user_data.get('reputation', 0)
                })
            
            # Sort by wealth
            user_wealth.sort(key=lambda x: x['total_wealth'], reverse=True)
            
            # Get top 50 users
            top_users = user_wealth[:50]
            
            return jsonify({
                'success': True,
                'data': {
                    'leaderboard': top_users,
                    'total_users': len(all_users),
                    'last_updated': datetime.now().isoformat()
                },
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            return jsonify({
                'error': 'Internal Error',
                'message': str(e),
                'status_code': 500
            }), 500
    
    @app.route('/api/v1/stats', methods=['GET'])
    @require_api_key('read')
    def get_bot_statistics():
        """Get bot statistics"""
        try:
            all_users = data_manager.get_all_users()
            prices = data_manager.load_prices()
            
            # Calculate basic statistics
            total_users = len(all_users)
            total_balance = sum(user.get('balance', 0) for user in all_users.values())
            total_bank = sum(user.get('bank', 0) for user in all_users.values())
            total_earned = sum(user.get('total_earned', 0) for user in all_users.values())
            total_spent = sum(user.get('total_spent', 0) for user in all_users.values())
            
            # Portfolio statistics
            portfolio_values = []
            for user in all_users.values():
                portfolio = user.get('portfolio', {})
                value = 0
                for coin, amount in portfolio.items():
                    if coin in prices:
                        value += amount * prices[coin].get('price', 0)
                portfolio_values.append(value)
            
            total_portfolio = sum(portfolio_values)
            avg_portfolio = total_portfolio / total_users if total_users > 0 else 0
            
            # Level statistics
            levels = [user.get('level', 1) for user in all_users.values()]
            avg_level = sum(levels) / len(levels) if levels else 0
            max_level = max(levels) if levels else 0
            
            # Market statistics
            total_market_cap = sum(coin.get('market_cap', 0) for coin in prices.values())
            
            return jsonify({
                'success': True,
                'data': {
                    'users': {
                        'total': total_users,
                        'average_level': round(avg_level, 2),
                        'max_level': max_level
                    },
                    'economy': {
                        'total_wealth': total_balance + total_bank + total_portfolio,
                        'circulating_money': total_balance,
                        'banked_money': total_bank,
                        'portfolio_value': total_portfolio,
                        'average_portfolio': round(avg_portfolio, 2),
                        'total_earned': total_earned,
                        'total_spent': total_spent
                    },
                    'market': {
                        'total_cryptocurrencies': len(prices),
                        'total_market_cap': total_market_cap
                    }
                },
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            return jsonify({
                'error': 'Internal Error',
                'message': str(e),
                'status_code': 500
            }), 500
    
    @app.route('/api/v1/auth/generate-key', methods=['POST'])
    @require_admin()
    def generate_api_key():
        """Generate a new API key (admin only)"""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({
                    'error': 'Invalid Request',
                    'message': 'JSON data required',
                    'status_code': 400
                }), 400
            
            user_id = data.get('user_id')
            permission_level = data.get('permission_level', 'read')
            expires_days = data.get('expires_days', 365)
            description = data.get('description', '')
            
            if not user_id:
                return jsonify({
                    'error': 'Missing Parameter',
                    'message': 'user_id is required',
                    'status_code': 400
                }), 400
            
            if permission_level not in ['read', 'write', 'admin']:
                return jsonify({
                    'error': 'Invalid Permission Level',
                    'message': 'permission_level must be read, write, or admin',
                    'status_code': 400
                }), 400
            
            # Generate API key
            api_key = auth_manager.generate_api_key(
                user_id=user_id,
                permission_level=permission_level,
                expires_days=expires_days,
                description=description
            )
            
            return jsonify({
                'success': True,
                'data': {
                    'api_key': api_key,
                    'user_id': user_id,
                    'permission_level': permission_level,
                    'expires_days': expires_days,
                    'description': description
                },
                'message': 'API key generated successfully',
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            return jsonify({
                'error': 'Internal Error',
                'message': str(e),
                'status_code': 500
            }), 500
    
    @app.route('/api/v1/auth/revoke-key', methods=['POST'])
    @require_admin()
    def revoke_api_key():
        """Revoke an API key (admin only)"""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({
                    'error': 'Invalid Request',
                    'message': 'JSON data required',
                    'status_code': 400
                }), 400
            
            api_key = data.get('api_key')
            
            if not api_key:
                return jsonify({
                    'error': 'Missing Parameter',
                    'message': 'api_key is required',
                    'status_code': 400
                }), 400
            
            # Revoke API key
            success = auth_manager.revoke_api_key(api_key)
            
            if success:
                return jsonify({
                    'success': True,
                    'message': 'API key revoked successfully',
                    'timestamp': datetime.now().isoformat()
                })
            else:
                return jsonify({
                    'error': 'API Key Not Found',
                    'message': 'The specified API key does not exist',
                    'status_code': 404
                }), 404
            
        except Exception as e:
            return jsonify({
                'error': 'Internal Error',
                'message': str(e),
                'status_code': 500
            }), 500
    
    @app.route('/api/v1/users/<user_id>/balance', methods=['POST'])
    @require_admin()
    def update_user_balance(user_id):
        """Update user balance (admin only)"""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({
                    'error': 'Invalid Request',
                    'message': 'JSON data required',
                    'status_code': 400
                }), 400
            
            user_data = data_manager.load_user_data(user_id)
            
            if not user_data:
                return jsonify({
                    'error': 'User Not Found',
                    'message': f'User {user_id} does not exist',
                    'status_code': 404
                }), 404
            
            # Update balance
            if 'balance' in data:
                user_data['balance'] = float(data['balance'])
            
            if 'bank' in data:
                user_data['bank'] = float(data['bank'])
            
            # Save updated data
            success = data_manager.save_user_data(user_id, user_data)
            
            if success:
                return jsonify({
                    'success': True,
                    'data': {
                        'user_id': user_id,
                        'balance': user_data.get('balance', 0),
                        'bank': user_data.get('bank', 0)
                    },
                    'message': 'User balance updated successfully',
                    'timestamp': datetime.now().isoformat()
                })
            else:
                return jsonify({
                    'error': 'Update Failed',
                    'message': 'Failed to save user data',
                    'status_code': 500
                }), 500
            
        except Exception as e:
            return jsonify({
                'error': 'Internal Error',
                'message': str(e),
                'status_code': 500
            }), 500
    
    @app.route('/api/v1/market/prices', methods=['POST'])
    @require_admin()
    def update_market_prices(coin_name=None):
        """Update cryptocurrency prices (admin only)"""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({
                    'error': 'Invalid Request',
                    'message': 'JSON data required',
                    'status_code': 400
                }), 400
            
            prices = data_manager.load_prices()
            
            if not prices:
                return jsonify({
                    'error': 'Market Data Unavailable',
                    'message': 'No market data available',
                    'status_code': 503
                }), 503
            
            updated_coins = []
            
            # Update specified coins
            for coin_name, new_price in data.items():
                if coin_name in prices:
                    old_price = prices[coin_name].get('price', 0)
                    prices[coin_name]['price'] = float(new_price)
                    
                    # Calculate price change
                    if old_price > 0:
                        price_change = ((new_price - old_price) / old_price) * 100
                        prices[coin_name]['price_change'] = price_change
                    
                    prices[coin_name]['last_update'] = datetime.now().isoformat()
                    updated_coins.append(coin_name)
            
            # Save updated prices
            success = data_manager.save_prices(prices)
            
            if success:
                return jsonify({
                    'success': True,
                    'data': {
                        'updated_coins': updated_coins,
                        'total_updated': len(updated_coins)
                    },
                    'message': 'Market prices updated successfully',
                    'timestamp': datetime.now().isoformat()
                })
            else:
                return jsonify({
                    'error': 'Update Failed',
                    'message': 'Failed to save price data',
                    'status_code': 500
                }), 500
            
        except Exception as e:
            return jsonify({
                'error': 'Internal Error',
                'message': str(e),
                'status_code': 500
            }), 500


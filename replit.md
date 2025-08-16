# Overview

SimCoin is a comprehensive Discord economy bot that simulates a virtual cryptocurrency and economy system. Users can work, mine, trade cryptocurrencies, buy properties, play games, engage in social activities, and participate in seasonal events. The bot features a sophisticated market system with realistic price fluctuations, global events that affect gameplay, and an extensive progression system with levels and experience points.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Core Architecture
The bot follows a modular command-based architecture using Discord.py with the following key components:

### Command System
- **Cogs Pattern**: Commands are organized into separate cog modules (admin, core, crime, economy, games, invite, legal, market, property, social, utility) for better organization and maintainability
- **Hybrid Commands**: Supports both traditional prefix commands and modern slash commands for better user experience
- **Channel Restrictions**: Implements server-specific channel restrictions to control where bot commands can be used

### Data Management
- **File-based Storage**: Uses JSON files for data persistence with a centralized DataManager class
- **User Data**: Individual user profiles stored as separate JSON files in `/data/users/` directory
- **Global Data**: Market prices, settings, events, and other shared data stored in dedicated JSON files
- **Automatic Initialization**: Creates default data files and directories on first run

### Market System
- **Price Engine**: Sophisticated cryptocurrency price simulation with realistic volatility, trends, and market events
- **Multiple Cryptocurrencies**: Supports Bitcoin, Ethereum, Litecoin, Dogecoin, Cardano, and other major cryptocurrencies
- **Dynamic Pricing**: Prices update based on volatility algorithms, global events, and market conditions
- **Trading System**: Users can buy/sell cryptocurrencies with portfolio tracking

### Event Management
- **Global Events**: Time-limited events that affect all users (coin rain, double XP, market volatility)
- **Seasonal System**: Season-based bonuses and special content that changes throughout the year
- **Market Events**: Specific events that impact cryptocurrency prices and trading

### Economy Features
- **Work System**: Users can work different jobs with cooldowns and experience gain
- **Mining System**: Cryptocurrency mining with efficiency upgrades and realistic mechanics
- **Property System**: Real estate buying/selling with rental income and appreciation
- **Banking**: Secure money storage with interest rates
- **Shop System**: Items that provide gameplay bonuses and status symbols

### Gaming Features
- **Gambling Games**: Blackjack, slots, lottery, and other chance-based games
- **Crime System**: Risk/reward activities like robbing and heists with jail consequences
- **Social Features**: Marriage system, gifting, reputation tracking

### Security & Rate Limiting
- **Cooldown Management**: Command-specific cooldowns to prevent spam and maintain game balance
- **Rate Limiting**: Advanced rate limiting system with different tiers for various command types
- **Permission System**: Role-based permissions for administrative functions

## API Server
- **REST API**: Flask-based API server for external integrations and web dashboard
- **Authentication**: JWT-based authentication with API key management
- **CORS Support**: Cross-origin resource sharing for web interfaces
- **Comprehensive Endpoints**: Full CRUD operations for user data, market data, and bot management

## Testing & Development
- **Console Tester**: Standalone testing utility for functionality verification without Discord
- **Unit Tests**: Comprehensive test suite covering core functionality
- **Modular Design**: Easy to extend with new features and commands

# External Dependencies

## Core Dependencies
- **Discord.py**: Primary library for Discord bot functionality and interactions
- **Flask**: Web framework for the REST API server
- **Flask-CORS**: Cross-origin resource sharing support for the API
- **aiohttp**: Asynchronous HTTP client for webhook notifications and external API calls
- **PyJWT**: JSON Web Token implementation for API authentication

## System Dependencies
- **psutil**: System monitoring for bot statistics and performance metrics
- **asyncio**: Asynchronous programming support for concurrent operations
- **threading**: Multi-threading support for running API server alongside bot

## Data Storage
- **JSON Files**: Primary data storage using Python's built-in json module
- **File System**: Local file system for user data, market data, and configuration storage
- **No Database**: Currently uses file-based storage but designed to easily migrate to database systems

## External Services
- **Discord Webhooks**: For status notifications and alerts
- **Environment Variables**: Configuration through environment variables for sensitive data like API keys and admin IDs

## Development Tools
- **unittest**: Built-in testing framework for unit tests
- **tempfile**: Temporary file management for testing environments
- **secrets**: Cryptographically secure random number generation for API keys
- **hashlib**: Hash functions for data integrity and security features

Note: The application is designed to be easily extendable to use PostgreSQL with Drizzle ORM if database storage becomes necessary for scaling.
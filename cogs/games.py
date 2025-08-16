import discord
from discord.ext import commands
from discord import app_commands
import json
import random
from datetime import datetime, timedelta
from utils.data_manager import DataManager

class GamesCommands(commands.Cog):
    """Gaming and gambling commands"""
    
    def __init__(self, bot):
        self.bot = bot
        self.data_manager = DataManager()
        
    def check_channel_permission(self, interaction_or_message):
        """Check if commands are allowed in this channel"""
        guild_id = None
        channel_id = None
        
        if hasattr(interaction_or_message, 'guild') and interaction_or_message.guild:
            guild_id = str(interaction_or_message.guild.id)
            if hasattr(interaction_or_message, 'channel'):
                channel_id = str(interaction_or_message.channel.id)
            elif hasattr(interaction_or_message, 'channel_id'):
                channel_id = str(interaction_or_message.channel_id)
        
        if not guild_id:
            return True
        
        try:
            with open('data/channel_settings.json', 'r') as f:
                settings = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return True
        
        restricted_channel = settings.get(guild_id, {}).get('sim_channel')
        if restricted_channel and channel_id != restricted_channel:
            return False
        
        return True
    
    @app_commands.command(name="blackjack", description="Play blackjack against the dealer")
    async def blackjack_slash(self, interaction: discord.Interaction, bet: int):
        """Blackjack game"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        user_id = str(interaction.user.id)
        user_data = self.data_manager.load_user_data(user_id)
        
        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Validate bet
        if bet <= 0:
            embed = discord.Embed(
                title="❌ Invalid Bet",
                description="Bet amount must be positive!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        if bet > user_data.get('balance', 0):
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${bet} to play, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Create deck and deal cards
        suits = ['♠️', '♥️', '♦️', '♣️']
        ranks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']
        deck = [(rank, suit) for suit in suits for rank in ranks]
        random.shuffle(deck)
        
        # Deal initial cards
        player_cards = [deck.pop(), deck.pop()]
        dealer_cards = [deck.pop(), deck.pop()]
        
        def card_value(card):
            rank = card[0]
            if rank in ['J', 'Q', 'K']:
                return 10
            elif rank == 'A':
                return 11
            else:
                return int(rank)
        
        def hand_value(cards):
            value = sum(card_value(card) for card in cards)
            aces = sum(1 for card in cards if card[0] == 'A')
            
            # Adjust for aces
            while value > 21 and aces > 0:
                value -= 10
                aces -= 1
            
            return value
        
        def format_cards(cards, hide_first=False):
            if hide_first:
                return f"🎴 {cards[1][0]}{cards[1][1]}"
            return " ".join(f"{card[0]}{card[1]}" for card in cards)
        
        player_value = hand_value(player_cards)
        dealer_value = hand_value(dealer_cards)
        
        # Check for blackjack
        player_blackjack = player_value == 21 and len(player_cards) == 2
        dealer_blackjack = dealer_value == 21 and len(dealer_cards) == 2
        
        if player_blackjack and dealer_blackjack:
            # Push (tie)
            result = "It's a tie! Both got blackjack."
            winnings = 0
            color = 0x3498db
        elif player_blackjack:
            # Player wins with blackjack
            result = "🎉 Blackjack! You win!"
            winnings = int(bet * 1.5)  # 3:2 payout
            color = 0x00ff00
        elif dealer_blackjack:
            # Dealer wins with blackjack
            result = "💥 Dealer has blackjack! You lose."
            winnings = -bet
            color = 0xff0000
        else:
            # Continue game - for simplicity, dealer plays automatically
            # Player would get 21 or bust
            while dealer_value < 17:
                dealer_cards.append(deck.pop())
                dealer_value = hand_value(dealer_cards)
            
            if player_value > 21:
                result = "💥 Bust! You lose."
                winnings = -bet
                color = 0xff0000
            elif dealer_value > 21:
                result = "🎉 Dealer busts! You win!"
                winnings = bet
                color = 0x00ff00
            elif player_value > dealer_value:
                result = "🎉 You win!"
                winnings = bet
                color = 0x00ff00
            elif dealer_value > player_value:
                result = "💥 Dealer wins! You lose."
                winnings = -bet
                color = 0xff0000
            else:
                result = "It's a tie!"
                winnings = 0
                color = 0x3498db
        
        # Apply global event bonuses
        if winnings > 0 and hasattr(self.bot, 'event_manager') and self.bot.event_manager:
            gambling_multiplier = self.bot.event_manager.get_gambling_multiplier()
            winnings = int(winnings * gambling_multiplier)
        
        # Update user balance
        user_data['balance'] = user_data.get('balance', 0) + winnings
        if winnings > 0:
            user_data['total_earned'] = user_data.get('total_earned', 0) + winnings
        else:
            user_data['total_spent'] = user_data.get('total_spent', 0) + abs(winnings)
        
        self.data_manager.save_user_data(user_id, user_data)
        
        embed = discord.Embed(
            title="🃏 Blackjack Game",
            description=result,
            color=color
        )
        
        embed.add_field(
            name="🎯 Your Hand",
            value=f"{format_cards(player_cards)}\nValue: {player_value}",
            inline=True
        )
        
        embed.add_field(
            name="🎴 Dealer's Hand",
            value=f"{format_cards(dealer_cards)}\nValue: {dealer_value}",
            inline=True
        )
        
        embed.add_field(
            name="💰 Bet",
            value=f"${bet}",
            inline=True
        )
        
        if winnings > 0:
            embed.add_field(
                name="🎉 Winnings",
                value=f"${winnings}",
                inline=True
            )
        elif winnings < 0:
            embed.add_field(
                name="💸 Lost",
                value=f"${abs(winnings)}",
                inline=True
            )
        
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="slots", description="Play the slot machine")
    async def slots_slash(self, interaction: discord.Interaction, bet: int):
        """Slot machine game"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        user_id = str(interaction.user.id)
        user_data = self.data_manager.load_user_data(user_id)
        
        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Validate bet
        if bet <= 0:
            embed = discord.Embed(
                title="❌ Invalid Bet",
                description="Bet amount must be positive!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        if bet > user_data.get('balance', 0):
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${bet} to play, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Slot machine symbols and their weights
        symbols = {
            '🍒': {'weight': 40, 'payout': 2},
            '🍋': {'weight': 35, 'payout': 3},
            '🍊': {'weight': 30, 'payout': 4},
            '🍇': {'weight': 25, 'payout': 5},
            '🔔': {'weight': 15, 'payout': 10},
            '💎': {'weight': 8, 'payout': 20},
            '🎰': {'weight': 5, 'payout': 50},
            '💰': {'weight': 2, 'payout': 100}
        }
        
        # Create weighted list
        weighted_symbols = []
        for symbol, data in symbols.items():
            weighted_symbols.extend([symbol] * data['weight'])
        
        # Spin the slots
        result = [random.choice(weighted_symbols) for _ in range(3)]
        
        # Calculate winnings
        winnings = 0
        result_type = ""
        
        if result[0] == result[1] == result[2]:
            # Three of a kind
            symbol = result[0]
            multiplier = symbols[symbol]['payout']
            winnings = bet * multiplier
            result_type = f"🎉 JACKPOT! Three {symbol}'s!"
            color = 0x00ff00
        elif result[0] == result[1] or result[1] == result[2] or result[0] == result[2]:
            # Two of a kind
            winnings = bet // 2
            result_type = "✨ Two of a kind!"
            color = 0x3498db
        else:
            # No match
            winnings = -bet
            result_type = "💸 No match! Better luck next time."
            color = 0xff0000
        
        # Apply global event bonuses
        if winnings > 0 and hasattr(self.bot, 'event_manager') and self.bot.event_manager:
            gambling_multiplier = self.bot.event_manager.get_gambling_multiplier()
            winnings = int(winnings * gambling_multiplier)
        
        # Update user balance
        user_data['balance'] = user_data.get('balance', 0) + winnings
        if winnings > 0:
            user_data['total_earned'] = user_data.get('total_earned', 0) + winnings
        else:
            user_data['total_spent'] = user_data.get('total_spent', 0) + abs(winnings)
        
        self.data_manager.save_user_data(user_id, user_data)
        
        embed = discord.Embed(
            title="🎰 Slot Machine",
            description=result_type,
            color=color
        )
        
        # Show the slot machine result
        slot_display = f"┌─────────────┐\n│ {result[0]} │ {result[1]} │ {result[2]} │\n└─────────────┘"
        
        embed.add_field(
            name="🎲 Result",
            value=f"```{slot_display}```",
            inline=False
        )
        
        embed.add_field(
            name="💰 Bet",
            value=f"${bet}",
            inline=True
        )
        
        if winnings > 0:
            embed.add_field(
                name="🎉 Winnings",
                value=f"${winnings}",
                inline=True
            )
        elif winnings < 0:
            embed.add_field(
                name="💸 Lost",
                value=f"${abs(winnings)}",
                inline=True
            )
        
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        
        # Show payout table
        embed.add_field(
            name="💰 Payout Table",
            value="🍒🍒🍒 = 2x\n🍋🍋🍋 = 3x\n🍊🍊🍊 = 4x\n🍇🍇🍇 = 5x\n🔔🔔🔔 = 10x\n💎💎💎 = 20x\n🎰🎰🎰 = 50x\n💰💰💰 = 100x",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="coinflip", description="Flip a coin and bet on the outcome")
    async def coinflip_slash(self, interaction: discord.Interaction, bet: int, choice: str):
        """Coinflip game"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        user_id = str(interaction.user.id)
        user_data = self.data_manager.load_user_data(user_id)
        
        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Validate bet
        if bet <= 0:
            embed = discord.Embed(
                title="❌ Invalid Bet",
                description="Bet amount must be positive!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        if bet > user_data.get('balance', 0):
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${bet} to play, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Validate choice
        choice = choice.lower()
        if choice not in ['heads', 'tails', 'h', 't']:
            embed = discord.Embed(
                title="❌ Invalid Choice",
                description="Choose 'heads' or 'tails' (or 'h'/'t').",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Normalize choice
        if choice in ['h', 'heads']:
            user_choice = 'heads'
            user_emoji = '👑'
        else:
            user_choice = 'tails'
            user_emoji = '🪙'
        
        # Flip the coin
        flip_result = random.choice(['heads', 'tails'])
        flip_emoji = '👑' if flip_result == 'heads' else '🪙'
        
        # Determine outcome
        if user_choice == flip_result:
            # Win
            winnings = bet
            result = f"🎉 You win! The coin landed on {flip_result}!"
            color = 0x00ff00
        else:
            # Lose
            winnings = -bet
            result = f"💸 You lose! The coin landed on {flip_result}."
            color = 0xff0000
        
        # Apply global event bonuses
        if winnings > 0 and hasattr(self.bot, 'event_manager') and self.bot.event_manager:
            gambling_multiplier = self.bot.event_manager.get_gambling_multiplier()
            winnings = int(winnings * gambling_multiplier)
        
        # Update user balance
        user_data['balance'] = user_data.get('balance', 0) + winnings
        if winnings > 0:
            user_data['total_earned'] = user_data.get('total_earned', 0) + winnings
        else:
            user_data['total_spent'] = user_data.get('total_spent', 0) + abs(winnings)
        
        self.data_manager.save_user_data(user_id, user_data)
        
        embed = discord.Embed(
            title="🪙 Coin Flip",
            description=result,
            color=color
        )
        
        embed.add_field(
            name="🎯 Your Choice",
            value=f"{user_emoji} {user_choice.title()}",
            inline=True
        )
        
        embed.add_field(
            name="🎲 Result",
            value=f"{flip_emoji} {flip_result.title()}",
            inline=True
        )
        
        embed.add_field(
            name="💰 Bet",
            value=f"${bet}",
            inline=True
        )
        
        if winnings > 0:
            embed.add_field(
                name="🎉 Winnings",
                value=f"${winnings}",
                inline=True
            )
        elif winnings < 0:
            embed.add_field(
                name="💸 Lost",
                value=f"${abs(winnings)}",
                inline=True
            )
        
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="lottery", description="Buy a lottery ticket")
    async def lottery_slash(self, interaction: discord.Interaction):
        """Lottery system"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        user_id = str(interaction.user.id)
        user_data = self.data_manager.load_user_data(user_id)
        
        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        ticket_price = 100
        
        if user_data.get('balance', 0) < ticket_price:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${ticket_price} to buy a lottery ticket, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Check if user already bought a ticket today
        last_ticket = user_data.get('last_lottery_ticket')
        if last_ticket:
            last_ticket_time = datetime.fromisoformat(last_ticket)
            if datetime.now().date() == last_ticket_time.date():
                embed = discord.Embed(
                    title="⏰ Already Purchased",
                    description="You can only buy one lottery ticket per day! Come back tomorrow.",
                    color=0xff9900
                )
                await interaction.response.send_message(embed=embed)
                return
        
        # Generate lottery numbers
        user_numbers = sorted(random.sample(range(1, 50), 6))
        winning_numbers = sorted(random.sample(range(1, 50), 6))
        
        # Check matches
        matches = len(set(user_numbers) & set(winning_numbers))
        
        # Calculate prize
        prize_table = {
            6: 10000,  # Jackpot
            5: 1000,   # Second prize
            4: 200,    # Third prize
            3: 50,     # Fourth prize
            2: 10,     # Fifth prize
            1: 0,      # No prize
            0: 0       # No prize
        }
        
        prize = prize_table.get(matches, 0)
        
        # Deduct ticket cost
        user_data['balance'] -= ticket_price
        user_data['total_spent'] = user_data.get('total_spent', 0) + ticket_price
        user_data['last_lottery_ticket'] = datetime.now().isoformat()
        
        # Add prize if any
        if prize > 0:
            user_data['balance'] += prize
            user_data['total_earned'] = user_data.get('total_earned', 0) + prize
        
        self.data_manager.save_user_data(user_id, user_data)
        
        # Create result embed
        if matches >= 3:
            color = 0x00ff00
            title = "🎉 Lottery Winner!"
        elif matches > 0:
            color = 0x3498db
            title = "🎫 Lottery Results"
        else:
            color = 0xff9900
            title = "🎫 Lottery Results"
        
        embed = discord.Embed(
            title=title,
            color=color
        )
        
        embed.add_field(
            name="🎯 Your Numbers",
            value=" ".join(f"`{num:02d}`" for num in user_numbers),
            inline=False
        )
        
        embed.add_field(
            name="🏆 Winning Numbers",
            value=" ".join(f"`{num:02d}`" for num in winning_numbers),
            inline=False
        )
        
        embed.add_field(
            name="✅ Matches",
            value=f"{matches} out of 6",
            inline=True
        )
        
        embed.add_field(
            name="💰 Ticket Cost",
            value=f"${ticket_price}",
            inline=True
        )
        
        if prize > 0:
            embed.add_field(
                name="🎉 Prize Won",
                value=f"${prize}",
                inline=True
            )
        else:
            embed.add_field(
                name="💸 Prize",
                value="No prize",
                inline=True
            )
        
        embed.add_field(
            name="💳 New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        
        # Prize table
        embed.add_field(
            name="🏆 Prize Table",
            value="6 matches: $10,000\n5 matches: $1,000\n4 matches: $200\n3 matches: $50\n2 matches: $10",
            inline=False
        )
        
        embed.set_footer(text="New lottery draw every day! Good luck!")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(GamesCommands(bot))

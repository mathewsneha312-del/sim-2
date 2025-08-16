import discord
from discord.ext import commands
from discord import app_commands
import json
import random
from datetime import datetime, timedelta
from utils.data_manager import DataManager

class CrimeCommands(commands.Cog):
    """Crime and illegal activity commands"""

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

    def is_in_jail(self, user_id):
        """Check if user is in jail"""
        try:
            with open('data/jail_data.json', 'r') as f:
                jail_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return False

        if user_id in jail_data:
            release_time = datetime.fromisoformat(jail_data[user_id]['release_time'])
            if datetime.now() < release_time:
                return True
            else:
                # Remove from jail if time is up
                del jail_data[user_id]
                with open('data/jail_data.json', 'w') as f:
                    json.dump(jail_data, f, indent=2)
                return False
        return False

    def put_in_jail(self, user_id, minutes=20):
        """Put user in jail"""
        try:
            with open('data/jail_data.json', 'r') as f:
                jail_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            jail_data = {}

        release_time = datetime.now() + timedelta(minutes=minutes)
        jail_data[user_id] = {
            'release_time': release_time.isoformat(),
            'reason': 'Crime'
        }

        with open('data/jail_data.json', 'w') as f:
            json.dump(jail_data, f, indent=2)

    @commands.command(name="rob", aliases=['steal'])
    async def rob_prefix(self, ctx, target: discord.Member = None):
        """Rob command (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        user_id = str(ctx.author.id)
        
        # Check if user is in jail
        if self.is_in_jail(user_id):
            embed = discord.Embed(
                title="🚔 You're in Jail!",
                description="You can't commit crimes while in jail! Wait for your release.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        if not target or target == ctx.author:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You need to specify someone to rob! Usage: `sim rob @user`",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        user_data = self.data_manager.load_user_data(user_id)
        target_data = self.data_manager.load_user_data(str(target.id))

        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `sim start` to create one.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        if not target_data:
            embed = discord.Embed(
                title="❌ Target Has No Account",
                description=f"{target.mention} doesn't have a SimCoin account yet.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        target_balance = target_data.get('balance', 0)
        if target_balance < 100:
            embed = discord.Embed(
                title="💸 Target Too Poor",
                description=f"{target.mention} doesn't have enough money to be worth robbing.",
                color=0xff9900
            )
            await ctx.send(embed=embed)
            return

        # Calculate success rate (60% base)
        success_rate = 0.6
        level = user_data.get('level', 1)
        success_rate += (level * 0.01)  # 1% per level
        success_rate = min(success_rate, 0.85)  # Max 85%

        if random.random() <= success_rate:
            # Successful robbery
            steal_percentage = random.uniform(0.02, 0.05)  # 2-5%
            stolen_amount = target_balance * steal_percentage
            stolen_amount = min(stolen_amount, 1000)  # Max $1000

            # Update balances
            user_data['balance'] = user_data.get('balance', 0) + stolen_amount
            target_data['balance'] = target_balance - stolen_amount
            user_data['total_earned'] = user_data.get('total_earned', 0) + stolen_amount

            self.data_manager.save_user_data(user_id, user_data)
            self.data_manager.save_user_data(str(target.id), target_data)

            embed = discord.Embed(
                title="💰 Robbery Successful!",
                description=f"You successfully robbed {target.mention}!",
                color=0x00ff00
            )
            embed.add_field(name="💵 Stolen", value=f"${stolen_amount:.2f}", inline=True)
            embed.add_field(name="💳 Your Balance", value=f"${user_data['balance']:.2f}", inline=True)
        else:
            # Failed robbery - go to jail
            self.put_in_jail(user_id, 20)
            
            embed = discord.Embed(
                title="🚔 Robbery Failed!",
                description=f"You were caught trying to rob {target.mention}! You've been sent to jail for 20 minutes.",
                color=0xff0000
            )

        await ctx.send(embed=embed)

    @app_commands.command(name="rob", description="Rob another user (risk going to jail)")
    async def rob_slash(self, interaction: discord.Interaction, target: discord.Member):
        """Rob command (slash version)"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_id = str(interaction.user.id)
        
        # Check if user is in jail
        if self.is_in_jail(user_id):
            embed = discord.Embed(
                title="🚔 You're in Jail!",
                description="You can't commit crimes while in jail! Wait for your release.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        if target == interaction.user:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't rob yourself!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        user_data = self.data_manager.load_user_data(user_id)
        target_data = self.data_manager.load_user_data(str(target.id))

        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        if not target_data:
            embed = discord.Embed(
                title="❌ Target Has No Account",
                description=f"{target.mention} doesn't have a SimCoin account yet.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return

        target_balance = target_data.get('balance', 0)
        if target_balance < 100:
            embed = discord.Embed(
                title="💸 Target Too Poor",
                description=f"{target.mention} doesn't have enough money to be worth robbing.",
                color=0xff9900
            )
            await interaction.response.send_message(embed=embed)
            return

        # Calculate success rate (60% base)
        success_rate = 0.6
        level = user_data.get('level', 1)
        success_rate += (level * 0.01)  # 1% per level
        success_rate = min(success_rate, 0.85)  # Max 85%

        if random.random() <= success_rate:
            # Successful robbery
            steal_percentage = random.uniform(0.02, 0.05)  # 2-5%
            stolen_amount = target_balance * steal_percentage
            stolen_amount = min(stolen_amount, 1000)  # Max $1000

            # Update balances
            user_data['balance'] = user_data.get('balance', 0) + stolen_amount
            target_data['balance'] = target_balance - stolen_amount
            user_data['total_earned'] = user_data.get('total_earned', 0) + stolen_amount

            self.data_manager.save_user_data(user_id, user_data)
            self.data_manager.save_user_data(str(target.id), target_data)

            embed = discord.Embed(
                title="💰 Robbery Successful!",
                description=f"You successfully robbed {target.mention}!",
                color=0x00ff00
            )
            embed.add_field(name="💵 Stolen", value=f"${stolen_amount:.2f}", inline=True)
            embed.add_field(name="💳 Your Balance", value=f"${user_data['balance']:.2f}", inline=True)
        else:
            # Failed robbery - go to jail
            self.put_in_jail(user_id, 20)
            
            embed = discord.Embed(
                title="🚔 Robbery Failed!",
                description=f"You were caught trying to rob {target.mention}! You've been sent to jail for 20 minutes.",
                color=0xff0000
            )

        await interaction.response.send_message(embed=embed)

    @commands.command(name="jail_status", aliases=['jail'])
    async def jail_status_prefix(self, ctx):
        """Check jail status (prefix version)"""
        if not self.check_channel_permission(ctx):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await ctx.send(embed=embed)
            return

        user_id = str(ctx.author.id)
        
        try:
            with open('data/jail_data.json', 'r') as f:
                jail_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            jail_data = {}

        if user_id in jail_data:
            release_time = datetime.fromisoformat(jail_data[user_id]['release_time'])
            if datetime.now() < release_time:
                remaining = release_time - datetime.now()
                minutes = remaining.seconds // 60
                seconds = remaining.seconds % 60
                
                embed = discord.Embed(
                    title="🚔 You're in Jail!",
                    description=f"You're currently serving time in jail.",
                    color=0xff0000
                )
                embed.add_field(
                    name="⏰ Time Remaining",
                    value=f"{minutes}m {seconds}s",
                    inline=True
                )
                embed.add_field(
                    name="🚨 Reason",
                    value=jail_data[user_id].get('reason', 'Crime'),
                    inline=True
                )
            else:
                # Remove from jail
                del jail_data[user_id]
                with open('data/jail_data.json', 'w') as f:
                    json.dump(jail_data, f, indent=2)
                
                embed = discord.Embed(
                    title="🔓 Freedom!",
                    description="You're now free from jail! Try to stay out of trouble.",
                    color=0x00ff00
                )
        else:
            embed = discord.Embed(
                title="😇 Clean Record",
                description="You're not in jail! Keep up the good behavior.",
                color=0x00ff00
            )

        await ctx.send(embed=embed)

    @app_commands.command(name="jail_status", description="Check if you're in jail")
    async def jail_status_slash(self, interaction: discord.Interaction):
        """Check jail status (slash version)"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_id = str(interaction.user.id)
        
        try:
            with open('data/jail_data.json', 'r') as f:
                jail_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            jail_data = {}

        if user_id in jail_data:
            release_time = datetime.fromisoformat(jail_data[user_id]['release_time'])
            if datetime.now() < release_time:
                remaining = release_time - datetime.now()
                minutes = remaining.seconds // 60
                seconds = remaining.seconds % 60
                
                embed = discord.Embed(
                    title="🚔 You're in Jail!",
                    description=f"You're currently serving time in jail.",
                    color=0xff0000
                )
                embed.add_field(
                    name="⏰ Time Remaining",
                    value=f"{minutes}m {seconds}s",
                    inline=True
                )
                embed.add_field(
                    name="🚨 Reason",
                    value=jail_data[user_id].get('reason', 'Crime'),
                    inline=True
                )
            else:
                # Remove from jail
                del jail_data[user_id]
                with open('data/jail_data.json', 'w') as f:
                    json.dump(jail_data, f, indent=2)
                
                embed = discord.Embed(
                    title="🔓 Freedom!",
                    description="You're now free from jail! Try to stay out of trouble.",
                    color=0x00ff00
                )
        else:
            embed = discord.Embed(
                title="😇 Clean Record",
                description="You're not in jail! Keep up the good behavior.",
                color=0x00ff00
            )

        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(CrimeCommands(bot))

class CrimeCommands(commands.Cog):
    """Crime and illegal activity commands"""
    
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
    
    def load_jail_data(self):
        """Load jail data"""
        try:
            with open('data/jail_data.json', 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def save_jail_data(self, jail_data):
        """Save jail data"""
        import os
        os.makedirs('data', exist_ok=True)
        with open('data/jail_data.json', 'w') as f:
            json.dump(jail_data, f, indent=2)
    
    def is_in_jail(self, user_id):
        """Check if user is in jail"""
        jail_data = self.load_jail_data()
        if user_id not in jail_data:
            return False, None
        
        jail_info = jail_data[user_id]
        release_time = datetime.fromisoformat(jail_info['release_time'])
        
        if datetime.now() >= release_time:
            # User's sentence is complete
            del jail_data[user_id]
            self.save_jail_data(jail_data)
            return False, None
        
        return True, release_time
    
    def send_to_jail(self, user_id, crime, minutes=20):
        """Send user to jail"""
        jail_data = self.load_jail_data()
        
        jail_info = {
            'crime': crime,
            'jail_time': datetime.now().isoformat(),
            'release_time': (datetime.now() + timedelta(minutes=minutes)).isoformat(),
            'sentence_minutes': minutes
        }
        
        jail_data[user_id] = jail_info
        self.save_jail_data(jail_data)
    
    @app_commands.command(name="rob", description="Attempt to rob another user")
    async def rob_slash(self, interaction: discord.Interaction, user: discord.Member):
        """Rob another user"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        user_id = str(interaction.user.id)
        target_id = str(user.id)
        
        # Check if in jail
        in_jail, release_time = self.is_in_jail(user_id)
        if in_jail:
            remaining = release_time - datetime.now()
            hours = remaining.seconds // 3600
            minutes = (remaining.seconds % 3600) // 60
            
            embed = discord.Embed(
                title="🔒 You're in Jail!",
                description=f"You're currently serving time in jail and can't commit crimes.",
                color=0xff0000
            )
            embed.add_field(
                name="⏰ Release Time",
                value=f"{hours}h {minutes}m remaining",
                inline=True
            )
            await interaction.response.send_message(embed=embed)
            return
        
        if user_id == target_id:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't rob yourself! That's just moving money around.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        if user.bot:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't rob bots! They don't have money... or do they? 🤖",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        user_data = self.data_manager.load_user_data(user_id)
        target_data = self.data_manager.load_user_data(target_id)
        
        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        if not target_data:
            embed = discord.Embed(
                title="❌ Target Has No Account",
                description=f"{user.mention} doesn't have a SimCoin account to rob!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Check rob cooldown (1 hour)
        last_rob = user_data.get('last_rob')
        if last_rob:
            last_rob_time = datetime.fromisoformat(last_rob)
            if datetime.now() - last_rob_time < timedelta(hours=1):
                remaining = timedelta(hours=1) - (datetime.now() - last_rob_time)
                minutes = remaining.seconds // 60
                
                embed = discord.Embed(
                    title="⏰ Robbery Cooldown",
                    description=f"You need to lay low! Try again in {minutes} minutes.",
                    color=0xff9900
                )
                await interaction.response.send_message(embed=embed)
                return
        
        # Check if target has enough money to rob
        target_balance = target_data.get('balance', 0)
        if target_balance < 100:
            embed = discord.Embed(
                title="💸 Target Too Poor",
                description=f"{user.mention} doesn't have enough money to make this worthwhile. They need at least $100.",
                color=0xff9900
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Calculate success rate based on levels
        user_level = user_data.get('level', 1)
        target_level = target_data.get('level', 1)
        
        base_success_rate = 0.6  # 60% base success rate
        level_factor = (user_level - target_level) * 0.05  # 5% per level difference
        success_rate = max(0.2, min(0.8, base_success_rate + level_factor))  # Between 20% and 80%
        
        # Determine if robbery is successful
        if random.random() <= success_rate:
            # Successful robbery
            steal_percentage = random.uniform(0.02, 0.05)  # Steal 2-5% of their money
            stolen_amount = min(target_balance * steal_percentage, target_balance)
            
            # Update balances
            target_data['balance'] -= stolen_amount
            user_data['balance'] = user_data.get('balance', 0) + stolen_amount
            user_data['total_earned'] = user_data.get('total_earned', 0) + stolen_amount
            user_data['last_rob'] = datetime.now().isoformat()
            
            self.data_manager.save_user_data(user_id, user_data)
            self.data_manager.save_user_data(target_id, target_data)
            
            embed = discord.Embed(
                title="💰 Robbery Successful!",
                description=f"You successfully robbed {user.mention}!",
                color=0x00ff00
            )
            embed.add_field(
                name="💸 Amount Stolen",
                value=f"${stolen_amount:.2f}",
                inline=True
            )
            embed.add_field(
                name="💳 Your New Balance",
                value=f"${user_data['balance']:.2f}",
                inline=True
            )
            embed.add_field(
                name="🎯 Success Rate",
                value=f"{success_rate*100:.1f}%",
                inline=True
            )
            
            robbery_messages = [
                "You snuck into their house and found some cash!",
                "You pickpocketed them while they weren't looking!",
                "You hacked their digital wallet!",
                "You found their hidden stash!",
                "You convinced them to 'lend' you money!",
                "You distracted them and grabbed some coins!"
            ]
            
            embed.add_field(
                name="🕵️ What Happened",
                value=random.choice(robbery_messages),
                inline=False
            )
            
        else:
            # Failed robbery - go to jail
            jail_time = random.randint(15, 25)  # 15-25 minutes in jail
            self.send_to_jail(user_id, "Attempted Robbery", jail_time)
            
            user_data['last_rob'] = datetime.now().isoformat()
            self.data_manager.save_user_data(user_id, user_data)
            
            embed = discord.Embed(
                title="🚨 Robbery Failed!",
                description=f"You were caught trying to rob {user.mention}!",
                color=0xff0000
            )
            embed.add_field(
                name="🔒 Consequence",
                value=f"Sent to jail for {jail_time} minutes",
                inline=True
            )
            embed.add_field(
                name="💸 Fine",
                value="No money lost (this time)",
                inline=True
            )
            embed.add_field(
                name="🎯 Success Rate",
                value=f"{success_rate*100:.1f}%",
                inline=True
            )
            
            fail_messages = [
                "The police caught you red-handed!",
                "A security camera spotted you!",
                "They woke up and called the cops!",
                "You triggered their alarm system!",
                "A neighbor reported suspicious activity!",
                "You tripped and made too much noise!"
            ]
            
            embed.add_field(
                name="👮 What Happened",
                value=random.choice(fail_messages),
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="heist", description="Organize a heist for big money (high risk)")
    async def heist_slash(self, interaction: discord.Interaction):
        """Bank heist command"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        user_id = str(interaction.user.id)
        
        # Check if in jail
        in_jail, release_time = self.is_in_jail(user_id)
        if in_jail:
            remaining = release_time - datetime.now()
            hours = remaining.seconds // 3600
            minutes = (remaining.seconds % 3600) // 60
            
            embed = discord.Embed(
                title="🔒 You're in Jail!",
                description="You can't organize a heist from behind bars!",
                color=0xff0000
            )
            embed.add_field(
                name="⏰ Release Time",
                value=f"{hours}h {minutes}m remaining",
                inline=True
            )
            await interaction.response.send_message(embed=embed)
            return
        
        user_data = self.data_manager.load_user_data(user_id)
        
        if not user_data:
            embed = discord.Embed(
                title="❌ No Account Found",
                description="You need a SimCoin account first! Use `/start` to create one.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Check heist cooldown (4 hours)
        last_heist = user_data.get('last_heist')
        if last_heist:
            last_heist_time = datetime.fromisoformat(last_heist)
            if datetime.now() - last_heist_time < timedelta(hours=4):
                remaining = timedelta(hours=4) - (datetime.now() - last_heist_time)
                hours = remaining.seconds // 3600
                minutes = (remaining.seconds % 3600) // 60
                
                embed = discord.Embed(
                    title="⏰ Heist Cooldown",
                    description=f"You need to plan your next heist carefully! Try again in {hours}h {minutes}m.",
                    color=0xff9900
                )
                await interaction.response.send_message(embed=embed)
                return
        
        # Level requirement
        user_level = user_data.get('level', 1)
        if user_level < 5:
            embed = discord.Embed(
                title="❌ Level Requirement",
                description="You need to be at least level 5 to organize a heist! Gain experience by working and mining.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Equipment cost (must pay upfront)
        equipment_cost = 500
        if user_data.get('balance', 0) < equipment_cost:
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${equipment_cost} for heist equipment, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Deduct equipment cost
        user_data['balance'] -= equipment_cost
        user_data['total_spent'] = user_data.get('total_spent', 0) + equipment_cost
        user_data['last_heist'] = datetime.now().isoformat()
        
        # Calculate success rate (lower than robbery)
        base_success_rate = 0.4  # 40% base success rate
        level_bonus = (user_level - 5) * 0.02  # 2% per level above 5
        success_rate = min(0.7, base_success_rate + level_bonus)  # Max 70%
        
        # Determine outcome
        if random.random() <= success_rate:
            # Successful heist
            base_reward = random.randint(2000, 5000)
            level_bonus_reward = user_level * 100
            total_reward = base_reward + level_bonus_reward
            
            # Apply global event bonuses
            if hasattr(self.bot, 'event_manager') and self.bot.event_manager:
                event_multiplier = self.bot.event_manager.get_crime_multiplier()
                total_reward = int(total_reward * event_multiplier)
            
            user_data['balance'] += total_reward
            user_data['total_earned'] = user_data.get('total_earned', 0) + total_reward
            
            self.data_manager.save_user_data(user_id, user_data)
            
            embed = discord.Embed(
                title="💎 Heist Successful!",
                description="Your carefully planned heist paid off big time!",
                color=0x00ff00
            )
            embed.add_field(
                name="💰 Total Haul",
                value=f"${total_reward:,}",
                inline=True
            )
            embed.add_field(
                name="💸 Equipment Cost",
                value=f"${equipment_cost}",
                inline=True
            )
            embed.add_field(
                name="💵 Net Profit",
                value=f"${total_reward - equipment_cost:,}",
                inline=True
            )
            embed.add_field(
                name="💳 New Balance",
                value=f"${user_data['balance']:.2f}",
                inline=True
            )
            embed.add_field(
                name="🎯 Success Rate",
                value=f"{success_rate*100:.1f}%",
                inline=True
            )
            embed.add_field(
                name="📊 Level Bonus",
                value=f"${level_bonus_reward}",
                inline=True
            )
            
            heist_scenarios = [
                "You infiltrated the bank's security system and cracked the vault!",
                "Your team executed a perfect distraction while you emptied the safe!",
                "You discovered a secret passage into the treasure room!",
                "Your hacking skills bypassed all digital security measures!",
                "You posed as bank employees and walked out with bags of cash!",
                "Your inside contact provided the perfect opportunity!"
            ]
            
            embed.add_field(
                name="🎭 Heist Details",
                value=random.choice(heist_scenarios),
                inline=False
            )
            
        else:
            # Failed heist - longer jail time
            jail_time = random.randint(30, 60)  # 30-60 minutes in jail
            fine = random.randint(200, 800)  # Additional fine
            
            # Apply fine if user has money
            if user_data.get('balance', 0) >= fine:
                user_data['balance'] -= fine
                user_data['total_spent'] = user_data.get('total_spent', 0) + fine
                fine_applied = fine
            else:
                fine_applied = user_data.get('balance', 0)
                user_data['balance'] = 0
            
            self.send_to_jail(user_id, "Bank Heist", jail_time)
            self.data_manager.save_user_data(user_id, user_data)
            
            embed = discord.Embed(
                title="🚨 Heist Failed!",
                description="The authorities were ready for you! Your heist has failed spectacularly.",
                color=0xff0000
            )
            embed.add_field(
                name="🔒 Jail Time",
                value=f"{jail_time} minutes",
                inline=True
            )
            embed.add_field(
                name="💸 Total Losses",
                value=f"${equipment_cost + fine_applied:,}",
                inline=True
            )
            embed.add_field(
                name="🎯 Success Rate",
                value=f"{success_rate*100:.1f}%",
                inline=True
            )
            embed.add_field(
                name="💳 New Balance",
                value=f"${user_data['balance']:.2f}",
                inline=True
            )
            
            fail_scenarios = [
                "FBI agents were waiting inside the bank!",
                "Your getaway driver was actually an undercover cop!",
                "The bank's new AI security system predicted your every move!",
                "A rival criminal organization tipped off the police!",
                "Your equipment malfunctioned at the worst possible moment!",
                "Bank employees recognized you from security footage!"
            ]
            
            embed.add_field(
                name="👮 What Went Wrong",
                value=random.choice(fail_scenarios),
                inline=False
            )
            
            embed.add_field(
                name="⚖️ Charges",
                value=f"• Attempted Bank Robbery\n• Equipment: ${equipment_cost}\n• Fine: ${fine_applied}",
                inline=False
            )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="jail_status", description="Check if you're in jail and when you'll be released")
    async def jail_status_slash(self, interaction: discord.Interaction):
        """Check jail status"""
        if not self.check_channel_permission(interaction):
            embed = discord.Embed(
                title="❌ Wrong Channel",
                description="SimCoin commands are restricted to a specific channel in this server.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        user_id = str(interaction.user.id)
        in_jail, release_time = self.is_in_jail(user_id)
        
        if not in_jail:
            embed = discord.Embed(
                title="🆓 You're Free!",
                description="You're not currently in jail. Stay out of trouble!",
                color=0x00ff00
            )
            embed.add_field(
                name="💡 Crime Commands",
                value="• `/rob <user>` - Rob another user\n• `/heist` - Organize a bank heist",
                inline=False
            )
            await interaction.response.send_message(embed=embed)
            return
        
        jail_data = self.load_jail_data()
        jail_info = jail_data[user_id]
        
        remaining = release_time - datetime.now()
        hours = remaining.seconds // 3600
        minutes = (remaining.seconds % 3600) // 60
        
        embed = discord.Embed(
            title="🔒 Jail Status",
            description="You're currently serving time in jail for your crimes.",
            color=0xff0000
        )
        
        embed.add_field(
            name="⚖️ Crime Committed",
            value=jail_info['crime'],
            inline=True
        )
        
        embed.add_field(
            name="⏰ Time Remaining",
            value=f"{hours}h {minutes}m",
            inline=True
        )
        
        embed.add_field(
            name="📅 Release Time",
            value=release_time.strftime("%H:%M:%S"),
            inline=True
        )
        
        jail_time = datetime.fromisoformat(jail_info['jail_time'])
        embed.add_field(
            name="🕐 Sentence Started",
            value=jail_time.strftime("%H:%M:%S"),
            inline=True
        )
        
        embed.add_field(
            name="⏱️ Total Sentence",
            value=f"{jail_info['sentence_minutes']} minutes",
            inline=True
        )
        
        embed.add_field(
            name="💭 Reflection",
            value="Use this time to think about your choices. Crime doesn't pay... usually.",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(CrimeCommands(bot))

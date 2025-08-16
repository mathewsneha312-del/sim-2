import discord
from discord.ext import commands
from discord import app_commands
import json
import random
from datetime import datetime, timedelta
from utils.data_manager import DataManager

class SocialCommands(commands.Cog):
    """Social interaction commands"""
    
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
    
    @app_commands.command(name="marry", description="Propose marriage to another user")
    async def marry_slash(self, interaction: discord.Interaction, user: discord.Member):
        """Marriage proposal command"""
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
        
        # Check if trying to marry themselves
        if user_id == target_id:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't marry yourself! That's not how it works.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Check if target is a bot
        if user.bot:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't marry a bot! They don't have feelings... yet.",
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
                description=f"{user.mention} needs a SimCoin account first!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Check if already married
        if user_data.get('marriage'):
            try:
                current_partner = await self.bot.fetch_user(int(user_data['marriage']))
                embed = discord.Embed(
                    title="❌ Already Married",
                    description=f"You're already married to {current_partner.mention}! Use `/divorce` first.",
                    color=0xff0000
                )
            except:
                embed = discord.Embed(
                    title="❌ Already Married",
                    description="You're already married! Use `/divorce` first.",
                    color=0xff0000
                )
            await interaction.response.send_message(embed=embed)
            return
        
        if target_data.get('marriage'):
            embed = discord.Embed(
                title="❌ Already Married",
                description=f"{user.mention} is already married to someone else!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Create proposal view
        class MarriageView(discord.ui.View):
            def __init__(self, proposer, target, bot):
                super().__init__(timeout=300)  # 5 minute timeout
                self.proposer = proposer
                self.target = target
                self.bot = bot
                self.responded = False
            
            @discord.ui.button(label="💍 Accept", style=discord.ButtonStyle.green)
            async def accept_proposal(self, interaction: discord.Interaction, button: discord.ui.Button):
                if interaction.user.id != self.target.id:
                    await interaction.response.send_message("❌ Only the person being proposed to can respond!", ephemeral=True)
                    return
                
                if self.responded:
                    await interaction.response.send_message("❌ This proposal has already been responded to!", ephemeral=True)
                    return
                
                self.responded = True
                
                # Update both users' data
                proposer_data = self.bot.get_cog('SocialCommands').data_manager.load_user_data(str(self.proposer.id))
                target_data = self.bot.get_cog('SocialCommands').data_manager.load_user_data(str(self.target.id))
                
                # Double check they're still available
                if proposer_data.get('marriage') or target_data.get('marriage'):
                    embed = discord.Embed(
                        title="❌ Marriage Failed",
                        description="One of you got married to someone else while this proposal was pending!",
                        color=0xff0000
                    )
                    await interaction.response.edit_message(embed=embed, view=None)
                    return
                
                # Perform marriage
                proposer_data['marriage'] = str(self.target.id)
                target_data['marriage'] = str(self.proposer.id)
                
                # Marriage bonus
                bonus = 1000
                proposer_data['balance'] = proposer_data.get('balance', 0) + bonus
                target_data['balance'] = target_data.get('balance', 0) + bonus
                proposer_data['total_earned'] = proposer_data.get('total_earned', 0) + bonus
                target_data['total_earned'] = target_data.get('total_earned', 0) + bonus
                
                self.bot.get_cog('SocialCommands').data_manager.save_user_data(str(self.proposer.id), proposer_data)
                self.bot.get_cog('SocialCommands').data_manager.save_user_data(str(self.target.id), target_data)
                
                embed = discord.Embed(
                    title="💍 Congratulations!",
                    description=f"{self.proposer.mention} and {self.target.mention} are now married!",
                    color=0x00ff00
                )
                embed.add_field(
                    name="🎉 Marriage Bonus",
                    value=f"Both partners received ${bonus} as a wedding gift!",
                    inline=False
                )
                embed.add_field(
                    name="💕 Benefits",
                    value="• Share daily bonuses\n• Send gifts to each other\n• Appears in profile\n• Unlock couple commands",
                    inline=False
                )
                
                await interaction.response.edit_message(embed=embed, view=None)
            
            @discord.ui.button(label="💔 Decline", style=discord.ButtonStyle.red)
            async def decline_proposal(self, interaction: discord.Interaction, button: discord.ui.Button):
                if interaction.user.id != self.target.id:
                    await interaction.response.send_message("❌ Only the person being proposed to can respond!", ephemeral=True)
                    return
                
                if self.responded:
                    await interaction.response.send_message("❌ This proposal has already been responded to!", ephemeral=True)
                    return
                
                self.responded = True
                
                embed = discord.Embed(
                    title="💔 Proposal Declined",
                    description=f"{self.target.mention} declined {self.proposer.mention}'s marriage proposal.",
                    color=0xff0000
                )
                embed.add_field(
                    name="😢 Better Luck Next Time",
                    value="Don't give up! Love finds a way.",
                    inline=False
                )
                
                await interaction.response.edit_message(embed=embed, view=None)
            
            async def on_timeout(self):
                embed = discord.Embed(
                    title="⏰ Proposal Expired",
                    description="The marriage proposal has expired due to no response.",
                    color=0xff9900
                )
                
                # Try to edit the message, but don't error if it fails
                try:
                    await self.message.edit(embed=embed, view=None)
                except:
                    pass
        
        # Create proposal embed
        embed = discord.Embed(
            title="💍 Marriage Proposal",
            description=f"{interaction.user.mention} is proposing to {user.mention}!",
            color=0xf1c40f
        )
        embed.add_field(
            name="💕 Proposal Message",
            value=f"Will you marry me, {user.mention}? We could build a SimCoin empire together!",
            inline=False
        )
        embed.add_field(
            name="🎁 Benefits of Marriage",
            value="• $1,000 wedding bonus each\n• Share daily bonuses\n• Send gifts to partner\n• Special couple commands\n• Show relationship in profile",
            inline=False
        )
        embed.set_footer(text="This proposal will expire in 5 minutes.")
        
        view = MarriageView(interaction.user, user, self.bot)
        await interaction.response.send_message(embed=embed, view=view)
        
        # Store the message for timeout handling
        message = await interaction.original_response()
        view.message = message
    
    @app_commands.command(name="divorce", description="End your marriage")
    async def divorce_slash(self, interaction: discord.Interaction):
        """Divorce command"""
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
        
        marriage = user_data.get('marriage')
        if not marriage:
            embed = discord.Embed(
                title="❌ Not Married",
                description="You're not married! Use `/marry` to propose to someone.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Get partner data
        partner_data = self.data_manager.load_user_data(marriage)
        if partner_data:
            partner_data['marriage'] = None
            self.data_manager.save_user_data(marriage, partner_data)
        
        # Remove marriage from user
        user_data['marriage'] = None
        self.data_manager.save_user_data(user_id, user_data)
        
        # Try to get partner name
        try:
            partner = await self.bot.fetch_user(int(marriage))
            partner_name = partner.mention
        except:
            partner_name = "Unknown User"
        
        embed = discord.Embed(
            title="💔 Divorce Finalized",
            description=f"You and {partner_name} are no longer married.",
            color=0xff0000
        )
        embed.add_field(
            name="😢 End of an Era",
            value="Sometimes love doesn't last forever. You're both free to find new love.",
            inline=False
        )
        embed.add_field(
            name="💡 What's Next?",
            value="• You can marry someone else now\n• Your money and assets remain yours\n• Profile relationship status updated",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="gift", description="Send money to another user")
    async def gift_slash(self, interaction: discord.Interaction, user: discord.Member, amount: int):
        """Gift money command"""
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
        
        if user_id == target_id:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't gift money to yourself!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        if user.bot:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't gift money to bots!",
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
                description=f"{user.mention} needs a SimCoin account first!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Validate amount
        if amount <= 0:
            embed = discord.Embed(
                title="❌ Invalid Amount",
                description="Gift amount must be positive!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        if amount > user_data.get('balance', 0):
            embed = discord.Embed(
                title="❌ Insufficient Funds",
                description=f"You need ${amount} to send this gift, but you only have ${user_data.get('balance', 0):.2f}.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Check daily gift limit (prevent abuse)
        last_gift = user_data.get('last_gift_date')
        daily_gift_total = user_data.get('daily_gift_total', 0)
        
        if last_gift:
            last_gift_date = datetime.fromisoformat(last_gift).date()
            if last_gift_date == datetime.now().date():
                if daily_gift_total + amount > 5000:  # Daily limit of $5000
                    remaining = 5000 - daily_gift_total
                    embed = discord.Embed(
                        title="⏰ Daily Gift Limit",
                        description=f"You can only gift ${5000} per day. You have ${remaining} remaining today.",
                        color=0xff9900
                    )
                    await interaction.response.send_message(embed=embed)
                    return
            else:
                # Reset daily total for new day
                daily_gift_total = 0
        
        # Calculate fee (2% for non-married users, 1% for married couples)
        marriage = user_data.get('marriage')
        if marriage == target_id:
            fee_rate = 0.01  # 1% fee for married couples
            relationship = "💕 Married"
        else:
            fee_rate = 0.02  # 2% fee for others
            relationship = "👥 Friends"
        
        fee = int(amount * fee_rate)
        net_amount = amount - fee
        
        # Process transaction
        user_data['balance'] -= amount
        user_data['total_spent'] = user_data.get('total_spent', 0) + amount
        user_data['daily_gift_total'] = daily_gift_total + amount
        user_data['last_gift_date'] = datetime.now().isoformat()
        
        target_data['balance'] = target_data.get('balance', 0) + net_amount
        target_data['total_earned'] = target_data.get('total_earned', 0) + net_amount
        
        self.data_manager.save_user_data(user_id, user_data)
        self.data_manager.save_user_data(target_id, target_data)
        
        embed = discord.Embed(
            title="🎁 Gift Sent!",
            description=f"{interaction.user.mention} sent a gift to {user.mention}!",
            color=0x00ff00
        )
        embed.add_field(
            name="💰 Gift Amount",
            value=f"${amount}",
            inline=True
        )
        embed.add_field(
            name="💸 Transaction Fee",
            value=f"${fee}",
            inline=True
        )
        embed.add_field(
            name="💵 Amount Received",
            value=f"${net_amount}",
            inline=True
        )
        embed.add_field(
            name="💳 Your New Balance",
            value=f"${user_data['balance']:.2f}",
            inline=True
        )
        embed.add_field(
            name="🏷️ Relationship",
            value=relationship,
            inline=True
        )
        embed.add_field(
            name="📊 Daily Gift Total",
            value=f"${user_data['daily_gift_total']} / $5,000",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="reputation", description="Give reputation to another user")
    async def reputation_slash(self, interaction: discord.Interaction, user: discord.Member):
        """Give reputation command"""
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
        
        if user_id == target_id:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't give reputation to yourself!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        if user.bot:
            embed = discord.Embed(
                title="❌ Invalid Target",
                description="You can't give reputation to bots!",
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
                description=f"{user.mention} needs a SimCoin account first!",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed)
            return
        
        # Check cooldown (can only give rep to same user once per day)
        last_rep_given = user_data.get('last_reputation_given', {})
        today = datetime.now().date().isoformat()
        
        if target_id in last_rep_given:
            last_given_date = last_rep_given[target_id]
            if last_given_date == today:
                embed = discord.Embed(
                    title="⏰ Reputation Cooldown",
                    description=f"You already gave reputation to {user.mention} today. Come back tomorrow!",
                    color=0xff9900
                )
                await interaction.response.send_message(embed=embed)
                return
        
        # Give reputation
        target_data['reputation'] = target_data.get('reputation', 0) + 1
        
        # Update giver's last reputation given
        if 'last_reputation_given' not in user_data:
            user_data['last_reputation_given'] = {}
        user_data['last_reputation_given'][target_id] = today
        
        # Small monetary bonus for receiving reputation
        bonus = 25
        target_data['balance'] = target_data.get('balance', 0) + bonus
        target_data['total_earned'] = target_data.get('total_earned', 0) + bonus
        
        self.data_manager.save_user_data(user_id, user_data)
        self.data_manager.save_user_data(target_id, target_data)
        
        embed = discord.Embed(
            title="🏆 Reputation Given!",
            description=f"{interaction.user.mention} gave reputation to {user.mention}!",
            color=0x00ff00
        )
        embed.add_field(
            name="⭐ New Reputation",
            value=f"{target_data['reputation']} points",
            inline=True
        )
        embed.add_field(
            name="💰 Bonus",
            value=f"${bonus}",
            inline=True
        )
        embed.add_field(
            name="💡 Tip",
            value="High reputation shows you're a trusted community member!",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(SocialCommands(bot))

import discord
from discord.ext import commands, tasks
import sqlite3
import json
from datetime import datetime, timedelta
import asyncio

# Bot setup
intents = discord.Intents.default()
intents.presences = True  # Required to track what games people are playing
intents.members = True    # Required to access member data
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

# Database setup
def init_db():
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    
    # User ready status
    c.execute('''CREATE TABLE IF NOT EXISTS user_status
                 (user_id INTEGER PRIMARY KEY,
                  is_ready INTEGER,
                  selected_games TEXT,
                  last_updated TEXT)''')
    
    # Game history tracking
    c.execute('''CREATE TABLE IF NOT EXISTS game_history
                 (user_id INTEGER,
                  game_name TEXT,
                  last_played TEXT,
                  PRIMARY KEY (user_id, game_name))''')
    
    # Custom games added by users
    c.execute('''CREATE TABLE IF NOT EXISTS custom_games
                 (user_id INTEGER,
                  game_name TEXT,
                  PRIMARY KEY (user_id, game_name))''')
    
    conn.commit()
    conn.close()

# Database helper functions
def set_user_ready(user_id, is_ready, selected_games=None):
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    now = datetime.now().isoformat()
    games_json = json.dumps(selected_games if selected_games else [])
    c.execute('''INSERT OR REPLACE INTO user_status 
                 (user_id, is_ready, selected_games, last_updated)
                 VALUES (?, ?, ?, ?)''', (user_id, is_ready, games_json, now))
    conn.commit()
    conn.close()

def get_user_status(user_id):
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    c.execute('SELECT is_ready, selected_games, last_updated FROM user_status WHERE user_id = ?', (user_id,))
    result = c.fetchone()
    conn.close()
    if result:
        return {
            'is_ready': bool(result[0]),
            'selected_games': json.loads(result[1]),
            'last_updated': datetime.fromisoformat(result[2])
        }
    return None

def get_all_ready_users():
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    c.execute('SELECT user_id, selected_games FROM user_status WHERE is_ready = 1')
    results = c.fetchall()
    conn.close()
    return [(user_id, json.loads(games)) for user_id, games in results]

def track_game(user_id, game_name):
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    now = datetime.now().isoformat()
    c.execute('''INSERT OR REPLACE INTO game_history 
                 (user_id, game_name, last_played)
                 VALUES (?, ?, ?)''', (user_id, game_name, now))
    conn.commit()
    conn.close()

def get_recent_games(user_id, days=30):
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    cutoff = (datetime.now() - timedelta(days=days)).isoformat()
    c.execute('''SELECT game_name FROM game_history 
                 WHERE user_id = ? AND last_played > ?
                 ORDER BY last_played DESC''', (user_id, cutoff))
    results = c.fetchall()
    conn.close()
    return [game[0] for game in results]

def add_custom_game(user_id, game_name):
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    try:
        c.execute('INSERT INTO custom_games (user_id, game_name) VALUES (?, ?)', (user_id, game_name))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def get_custom_games(user_id):
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    c.execute('SELECT game_name FROM custom_games WHERE user_id = ?', (user_id,))
    results = c.fetchall()
    conn.close()
    return [game[0] for game in results]

def remove_custom_game(user_id, game_name):
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    c.execute('DELETE FROM custom_games WHERE user_id = ? AND game_name = ?', (user_id, game_name))
    conn.commit()
    conn.close()

# UI Components
class GameSelectView(discord.ui.View):
    def __init__(self, user_id, games):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.selected_games = []
        
        # Add game buttons (max 25 components per view, but we'll use 23 to leave room for control buttons)
        for i, game in enumerate(games[:23]):
            button = discord.ui.Button(
                label=game,
                style=discord.ButtonStyle.secondary,
                custom_id=f"game_{user_id}_{i}",
                row=i // 5  # Distribute across rows
            )
            button.callback = self.make_game_callback(game)
            self.add_item(button)
        
        # Done button
        done_button = discord.ui.Button(
            label="✅ Confirm Selection",
            style=discord.ButtonStyle.success,
            custom_id=f"done_{user_id}",
            row=4
        )
        done_button.callback = self.done_callback
        self.add_item(done_button)
    
    def make_game_callback(self, game_name):
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.user_id:
                await interaction.response.send_message("This isn't your ready check!", ephemeral=True)
                return
            
            # Toggle game selection
            if game_name in self.selected_games:
                self.selected_games.remove(game_name)
                # Update button style to show deselection
                for item in self.children:
                    if isinstance(item, discord.ui.Button) and item.label == game_name:
                        item.style = discord.ButtonStyle.secondary
            else:
                self.selected_games.append(game_name)
                # Update button style to show selection
                for item in self.children:
                    if isinstance(item, discord.ui.Button) and item.label == game_name:
                        item.style = discord.ButtonStyle.primary
            
            await interaction.response.edit_message(
                content=f"**Select games you're ready for:**\nSelected: {', '.join(self.selected_games) if self.selected_games else 'None'}",
                view=self
            )
        return callback
    
    async def done_callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This isn't your ready check!", ephemeral=True)
            return
        
        # Save the ready status with selected games
        set_user_ready(self.user_id, True, self.selected_games)
        
        # Notify other ready users
        await notify_ready_users(interaction.user, self.selected_games)
        
        # Update the main ready check view
        await interaction.response.edit_message(
            content=f"✅ You're now ready to play!\nGames: {', '.join(self.selected_games) if self.selected_games else 'Any game'}",
            view=ReadyCheckView(self.user_id)
        )

class ReadyCheckView(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=None)
        self.user_id = user_id
    
    @discord.ui.button(label="🎮 Mark Ready", style=discord.ButtonStyle.success, custom_id="ready_button")
    async def ready_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This isn't your ready check!", ephemeral=True)
            return
        
        # Get available games for this user
        recent_games = get_recent_games(self.user_id)
        custom_games = get_custom_games(self.user_id)
        all_games = list(set(recent_games + custom_games))  # Remove duplicates
        
        if not all_games:
            # No games to select, just mark as ready for anything
            set_user_ready(self.user_id, True, [])
            await notify_ready_users(interaction.user, [])
            await interaction.response.edit_message(
                content="✅ You're now ready to play any game!",
                view=ReadyCheckView(self.user_id)
            )
        else:
            # Show game selection
            await interaction.response.edit_message(
                content="**Select games you're ready for:**\nSelected: None",
                view=GameSelectView(self.user_id, all_games)
            )
    
    @discord.ui.button(label="❌ Not Ready", style=discord.ButtonStyle.danger, custom_id="not_ready_button")
    async def not_ready_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This isn't your ready check!", ephemeral=True)
            return
        
        set_user_ready(self.user_id, False, [])
        await interaction.response.edit_message(
            content="❌ You're marked as not ready",
            view=ReadyCheckView(self.user_id)
        )

# Notification function
async def notify_ready_users(new_ready_user, games):
    """Notify other ready users that someone is now ready"""
    ready_users = get_all_ready_users()
    
    for user_id, their_games in ready_users:
        if user_id == new_ready_user.id:
            continue  # Don't notify yourself
        
        # Check if there's a game match
        game_match = False
        matching_games = []
        
        if not games and not their_games:
            # Both ready for any game
            game_match = True
            matching_games = ["any game"]
        elif not games or not their_games:
            # One is ready for any game
            game_match = True
            matching_games = their_games if their_games else games
        else:
            # Check for overlapping games
            matching_games = list(set(games) & set(their_games))
            if matching_games:
                game_match = True
        
        if game_match:
            try:
                user = await bot.fetch_user(user_id)
                game_text = ", ".join(matching_games) if matching_games else "gaming"
                await user.send(f"🎮 **{new_ready_user.display_name}** is now ready to play {game_text}!")
            except:
                pass  # User might have DMs disabled

# Bot events
@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    init_db()
    auto_clear_status.start()  # Start background task
    print("Ready check bot is online!")

@bot.event
async def on_presence_update(before, after):
    """Track games that users play"""
    # Check if the user started playing a game
    if after.activity and after.activity.type == discord.ActivityType.playing:
        game_name = after.activity.name
        track_game(after.id, game_name)

# Commands
@bot.command()
async def setup(ctx):
    """Send the ready check interface to the user via DM"""
    if isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("You're already in DMs! Here's your ready check interface:", view=ReadyCheckView(ctx.author.id))
    else:
        try:
            await ctx.author.send("Here's your ready check interface! Click the buttons below to set your status:", view=ReadyCheckView(ctx.author.id))
            await ctx.send("✅ I've sent you a DM with your ready check interface!", delete_after=5)
        except discord.Forbidden:
            await ctx.send("❌ I couldn't DM you! Please enable DMs from server members.", delete_after=10)

@bot.command()
async def addgame(ctx, *, game_name: str):
    """Add a custom game to your list"""
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("Please use this command in DMs with the bot!", delete_after=5)
        return
    
    if add_custom_game(ctx.author.id, game_name):
        await ctx.send(f"✅ Added '{game_name}' to your game list!")
    else:
        await ctx.send(f"'{game_name}' is already in your game list!")

@bot.command()
async def removegame(ctx, *, game_name: str):
    """Remove a custom game from your list"""
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("Please use this command in DMs with the bot!", delete_after=5)
        return
    
    remove_custom_game(ctx.author.id, game_name)
    await ctx.send(f"✅ Removed '{game_name}' from your game list!")

@bot.command()
async def mygames(ctx):
    """Show your tracked and custom games"""
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("Please use this command in DMs with the bot!", delete_after=5)
        return
    
    recent = get_recent_games(ctx.author.id)
    custom = get_custom_games(ctx.author.id)
    
    message = "**Your Games:**\n\n"
    if recent:
        message += "📊 **Recently played (last 30 days):**\n" + "\n".join(f"- {game}" for game in recent) + "\n\n"
    if custom:
        message += "➕ **Custom games:**\n" + "\n".join(f"- {game}" for game in custom) + "\n\n"
    
    if not recent and not custom:
        message += "No games tracked yet! Play some games or use `!addgame <name>` to add custom ones."
    
    await ctx.send(message)

@bot.command()
async def whoready(ctx):
    """See who's currently ready to play"""
    if not isinstance(ctx.channel, discord.DMChannel):
        await ctx.send("Please use this command in DMs with the bot!", delete_after=5)
        return
    
    ready_users = get_all_ready_users()
    
    if not ready_users:
        await ctx.send("No one is currently marked as ready to play.")
        return
    
    message = "**Currently ready to play:**\n\n"
    for user_id, games in ready_users:
        try:
            user = await bot.fetch_user(user_id)
            game_text = ", ".join(games) if games else "any game"
            message += f"🎮 {user.display_name} - {game_text}\n"
        except:
            pass
    
    await ctx.send(message)

# Background task to auto-clear old ready statuses
@tasks.loop(minutes=1)
async def auto_clear_status():
    """Clear ready status after 1 hour of inactivity"""
    conn = sqlite3.connect('ready_bot.db')
    c = conn.cursor()
    
    one_hour_ago = (datetime.now() - timedelta(hours=1)).isoformat()
    
    # Get users whose status should be cleared
    c.execute('SELECT user_id FROM user_status WHERE is_ready = 1 AND last_updated < ?', (one_hour_ago,))
    expired_users = c.fetchall()
    
    # Clear their status
    c.execute('UPDATE user_status SET is_ready = 0 WHERE last_updated < ?', (one_hour_ago,))
    conn.commit()
    conn.close()
    
    # Notify users their status was auto-cleared
    for (user_id,) in expired_users:
        try:
            user = await bot.fetch_user(user_id)
            await user.send("⏰ Your ready status has been automatically cleared after 1 hour of inactivity.")
        except:
            pass

@auto_clear_status.before_loop
async def before_auto_clear():
    await bot.wait_until_ready()

# Help command
@bot.command()
async def help_ready(ctx):
    """Show help information"""
    help_text = """
**Ready Check Bot - Commands**

`!setup` - Get the ready check interface in DMs
`!addgame <game name>` - Add a custom game to your list
`!removegame <game name>` - Remove a custom game
`!mygames` - View your tracked and custom games
`!whoready` - See who's currently ready to play

**How it works:**
1. Use `!setup` to get your ready check buttons in DMs
2. Click "🎮 Mark Ready" when you want to play
3. Select which games you're ready for (or none for any game)
4. Other ready users will be notified privately
5. You'll be notified when others mark ready
6. Your status auto-clears after 1 hour

**Privacy:**
- All interactions happen in DMs
- Only people who are ready get notifications
- No one knows you're checking unless you mark ready
"""
    await ctx.send(help_text)

# Run the bot
if __name__ == "__main__":
    # Replace with your bot token
    bot.run('YOUR_BOT_TOKEN_HERE')

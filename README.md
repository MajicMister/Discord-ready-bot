# Discord Ready Check Bot

A private, DM-based Discord bot that helps you coordinate gaming sessions with friends without the spam. Only notifies people who are also marked as ready to play!

## Features

✅ **Private DM-based interface** - No public spam, all interactions via DMs  
🎮 **Game-specific ready checks** - Mark yourself ready for specific games or any game  
🤖 **Auto-game tracking** - Automatically detects games you've played in the last 30 days  
➕ **Custom game list** - Add games manually if Discord doesn't detect them  
🔔 **Smart notifications** - Only notifies people who are also marked as ready  
⏰ **Auto-clear** - Status automatically clears after 1 hour  
🎯 **Game matching** - Only get notified about games you're interested in

## Setup Instructions

### 1. Create the Discord Bot

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application" and give it a name (e.g., "Ready Check Bot")
3. Go to the "Bot" tab on the left
4. Click "Add Bot" and confirm
5. **Important:** Under "Privileged Gateway Intents", enable:
   - ✅ Presence Intent (to track games)
   - ✅ Server Members Intent (to access member data)
   - ✅ Message Content Intent
6. Under "Token", click "Reset Token" and copy it (you'll need this later)

### 2. Invite the Bot to Your Server

1. In the Developer Portal, go to "OAuth2" → "URL Generator"
2. Select these scopes:
   - ✅ `bot`
3. Select these bot permissions:
   - ✅ Send Messages
   - ✅ Read Message History
4. Copy the generated URL at the bottom
5. Open the URL in your browser and invite the bot to your server

### 3. Install Python Dependencies

Make sure you have Python 3.8 or higher installed, then run:

```bash
pip install -r requirements.txt
```

Or install discord.py directly:

```bash
pip install discord.py
```

### 4. Configure the Bot

1. Open `ready_bot.py` in a text editor
2. Find this line at the very bottom:
   ```python
   bot.run('YOUR_BOT_TOKEN_HERE')
   ```
3. Replace `'YOUR_BOT_TOKEN_HERE'` with your bot token from step 1
4. Save the file

### 5. Run the Bot

```bash
python ready_bot.py
```

You should see:
```
Ready check bot is online!
```

## How to Use

### Initial Setup

1. In your Discord server, type: `!setup`
2. The bot will send you a DM with your ready check interface
3. Keep this DM open - you'll use the buttons here to set your status

### Marking Yourself Ready

**Option 1: Ready for any game**
1. Click the "🎮 Mark Ready" button
2. If you have no games tracked, you'll be marked as ready for anything
3. Other ready users will be notified

**Option 2: Ready for specific games**
1. Click the "🎮 Mark Ready" button
2. You'll see buttons for games you've recently played or added manually
3. Click the games you're ready for (you can select multiple)
4. Click "✅ Confirm Selection"
5. Only people ready for the same games will be notified

### Marking Yourself Not Ready

Click the "❌ Not Ready" button to remove your ready status.

### Commands (use in DMs with the bot)

- `!setup` - Get the ready check interface
- `!addgame <game name>` - Add a custom game (e.g., `!addgame Minecraft`)
- `!removegame <game name>` - Remove a custom game
- `!mygames` - See all your tracked and custom games
- `!whoready` - See who's currently marked as ready
- `!help_ready` - Show help information

### Examples

**Add a custom game:**
```
!addgame Minecraft
```

**Mark ready for Minecraft:**
1. Click "🎮 Mark Ready"
2. Click the "Minecraft" button
3. Click "✅ Confirm Selection"

**See who's ready:**
```
!whoready
```

## How Notifications Work

**You mark yourself ready:**
- The bot checks who else is currently marked as ready
- If someone is ready for the same game (or ready for any game), they get a DM
- You get a DM when someone else marks themselves ready

**Privacy guarantees:**
- Nobody knows you're "looking" unless you mark ready
- No public channel messages
- Only mutual matches get revealed
- Your status auto-clears after 1 hour

## Game Tracking

The bot automatically tracks games you play in Discord if:
- Discord can detect the game (most games work)
- You've played it in the last 30 days
- The bot is in a server with you

If a game isn't detected, you can add it manually with `!addgame`.

## Troubleshooting

**Bot won't start:**
- Make sure you enabled all three Privileged Gateway Intents in the Developer Portal
- Check that your bot token is correct

**Can't receive DMs from the bot:**
- Right-click your server → Privacy Settings
- Enable "Allow direct messages from server members"

**Games aren't being tracked:**
- Make sure Presence Intent is enabled in the Developer Portal
- Your Discord activity status must be visible
- Some games may not be detected by Discord

**Bot doesn't respond:**
- Make sure the bot is online and running
- Check that the bot has permissions in your server

## Database

The bot uses SQLite to store:
- User ready status and selected games
- Game play history (last 30 days)
- Custom games you've added

Database file: `ready_bot.db` (created automatically)

## Privacy & Data

- All data is stored locally in the SQLite database
- Only tracks users who interact with the bot
- Game history is automatically cleaned (30-day rolling window)
- No data is shared outside your bot instance

## Customization

You can modify these settings in the code:

**Auto-clear duration** (currently 1 hour):
```python
one_hour_ago = (datetime.now() - timedelta(hours=1)).isoformat()
```
Change `hours=1` to whatever you prefer.

**Game history tracking period** (currently 30 days):
```python
def get_recent_games(user_id, days=30):
```
Change `days=30` to whatever you prefer.

## Running the Bot 24/7

For continuous operation, consider:
- Running on a cloud server (AWS, DigitalOcean, etc.)
- Using a Raspberry Pi at home
- Using a process manager like `screen` or `tmux`
- Using a Python package like `supervisor` or running as a systemd service

## Credits

Created for coordinating gaming sessions without the spam!

## License

Free to use and modify as needed.

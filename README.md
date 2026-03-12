# GitHub Streak Agent

A Python automation agent that automatically maintains your GitHub contribution streak by making daily commits. Built from scratch with no external dependencies on pre-built streak bots.

## Features

- **Automated Daily Commits**: Automatically creates commits to maintain your streak
- **Random Timing**: Commits at random times throughout the day for natural-looking activity
- **GitHub Authentication**: Uses Personal Access Token (PAT) for secure authentication
- **Retry Logic**: Automatic retry up to 3 times on push failure
- **Health Monitoring**: Built-in health check system
- **Comprehensive Logging**: Logs all activities to `logs/agent.log`
- **Cross-Platform**: Works on Linux, Windows, macOS, and can be deployed on servers, VPS, or Raspberry Pi

## Project Structure

```
github-streak-agent/
├── agent.py              # Main entry point
├── config.json           # Configuration file
├── logger.py             # Logging and health check module
├── scheduler.py          # Daily scheduling with random timing
├── utils/
│   ├── __init__.py
│   └── git_handler.py   # Git operations handler
├── logs/                 # Log files (created at runtime)
├── README.md             # This file
└── requirements.txt      # Python dependencies
```

## Prerequisites

- Python 3.7 or higher
- Git installed on the system
- GitHub account
- GitHub Personal Access Token

## Setup Instructions

### 1. Install Python Dependencies

Create a virtual environment (recommended):

```bash
# On Linux/macOS
python3 -m venv venv
source venv/bin/activate

# On Windows
python -m venv venv
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 2. Create GitHub Personal Access Token

1. Go to GitHub → Settings → Developer settings → Personal access tokens
2. Click "Generate new token (classic)"
3. Give it a name (e.g., "Streak Agent")
4. Select the following scopes:
   - `repo` (Full control of private repositories)
5. Click "Generate token"
6. **Copy the token immediately** - you won't see it again!

### 3. Configure the Agent

Edit `config.json` with your settings:

```json
{
    "github": {
        "repo_url": "https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git",
        "branch": "main",
        "username": "Your Name",
        "email": "your.email@example.com",
        "personal_access_token": "YOUR_GITHUB_PAT_HERE"
    },
    "scheduler": {
        "run_daily": true,
        "time_range": {
            "hour_min": 8,
            "hour_max": 22
        },
        "timezone": "UTC"
    },
    "commit": {
        "file": "streak_log.txt",
        "message_template": "Daily contribution update - {date}",
        "append_format": "[{timestamp}] Contribution streak maintained\n"
    },
    "logging": {
        "log_file": "logs/agent.log",
        "log_level": "INFO"
    },
    "retry": {
        "max_attempts": 3,
        "delay_seconds": 60
    },
    "health_check": {
        "enabled": true,
        "health_file": "logs/health.json"
    }
}
```

**Important Security Notes:**
- Never commit your `config.json` with the actual PAT to version control
- Add `config.json` to `.gitignore` if using a public repository
- Consider using environment variables for sensitive data in production

### 4. Test the Agent

Run a single test execution:

```bash
python agent.py --run-once
```

This will:
- Clone/pull the repository
- Add an entry to `streak_log.txt`
- Commit the changes
- Push to GitHub

## Deployment Instructions

### Linux Server / VPS

#### Method 1: Using Screen (Recommended for Beginners)

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Start the agent in a screen session:
```bash
screen -S streak-agent
python agent.py
```

3. Detach from screen: Press `Ctrl+A`, then `D`

4. Reattach later:
```bash
screen -r streak-agent
```

#### Method 2: Using systemd Service (Recommended for Production)

1. Create a systemd service file at `/etc/systemd/system/github-streak-agent.service`:

```ini
[Unit]
Description=GitHub Streak Agent
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/github-streak-agent
ExecStart=/usr/bin/python3 /path/to/github-streak-agent/agent.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

2. Enable and start the service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable github-streak-agent
sudo systemctl start github-streak-agent
```

3. Check status:
```bash
sudo systemctl status github-streak-agent
```

#### Method 3: Using Cron (Lightweight Option)

For cron-based execution (runs once per day):

1. Open crontab:
```bash
crontab -e
```

2. Add this line to run daily at 9 AM:
```
0 9 * * * cd /path/to/github-streak-agent && /usr/bin/python3 agent.py --run-once >> /path/to/github-streak-agent/logs/cron.log 2>&1
```

### Windows

#### Method 1: Task Scheduler

1. Open Task Scheduler (`taskschd.msc`)
2. Create Basic Task:
   - Name: GitHub Streak Agent
   - Trigger: Daily at a set time
3. Action: Start a program
   - Program: `python`
   - Arguments: `agent.py --run-once`
   - Start in: `C:\path\to\github-streak-agent`
4. Configure to run daily

#### Method 2: Running as Service (NSSM)

1. Download [NSSM](https://nssm.cc/download)
2. Install as Windows service:
```cmd
nssm install GitHubStreakAgent "C:\Python\python.exe" "C:\path\to\github-streak-agent\agent.py"
nssm set GitHubStreakAgent AppDirectory "C:\path\to\github-streak-agent"
nssm start GitHubStreakAgent
```

### Raspberry Pi

Follow the Linux systemd method above. The agent works great on Raspberry Pi!

```bash
# Install Python if not present
sudo apt update
sudo apt install python3 python3-pip

# Clone your agent repository
git clone your-agent-repo
cd github-streak-agent

# Install dependencies
pip3 install -r requirements.txt

# Run in screen or as service
```

### AWS EC2 / Cloud VM

1. Launch an EC2 instance (t2.micro or t3.nano is sufficient)
2. SSH into the instance
3. Follow the Linux deployment instructions above
4. The agent will run 24/7 maintaining your streak

## Usage

### Command Line Options

```bash
python agent.py [OPTIONS]

Options:
  -c, --config PATH    Path to config file (default: config.json)
  --run-once          Run once and exit
  --test-simple       Use simple scheduler for testing
  -h, --help          Show this message and exit
```

### Running Modes

1. **Daemon Mode** (default):
   - Runs continuously in background
   - Executes at random times between configured hours
   - Logs all activities

2. **Single Shot Mode** (`--run-once`):
   - Executes once and exits
   - Useful for cron jobs or testing

3. **Test Mode** (`--test-simple`):
   - Uses simple 24-hour interval scheduler
   - Good for testing functionality

## Health Monitoring

The agent creates a health check file at `logs/health.json`:

```json
{
  "status": "success",
  "last_updated": "2024-01-15T10:30:00",
  "last_run": "2024-01-15T09:15:00",
  "next_run": "2024-01-16T14:22:00",
  "commits_today": 1,
  "agent_version": "1.0.0"
}
```

## Troubleshooting

### Agent not pushing to GitHub

1. Check your PAT has correct permissions
2. Verify repository URL is correct
3. Check logs in `logs/agent.log`

### Duplicate commits

The agent checks if you've already committed today before making new commits.

### Permission denied errors

- On Linux: Ensure git has correct permissions
- Check if the repo directory is writable

### Agent not starting

- Verify Python version (3.7+)
- Ensure all dependencies are installed
- Check configuration file syntax

## Security Best Practices

1. **Never commit secrets**: Add `config.json` to `.gitignore`
2. **Use environment variables**: Consider storing PAT in environment variable
3. **Limit token scope**: Only grant necessary permissions
4. **Rotate tokens periodically**: Generate new PATs every few months

## Customization

### Custom Commit Messages

Edit `message_template` in config.json:
```json
"message_template": "Keeping the streak alive! - {date}"
```

### Custom File to Update

Change the `file` in config.json:
```json
"commit": {
    "file": "daily-notes.md"
}
```

### Random Time Range

Configure when commits happen:
```json
"scheduler": {
    "time_range": {
        "hour_min": 12,
        "hour_max": 20
    }
}
```

This will make commits between 12 PM and 8 PM.

## License

MIT License

## Contributing

Contributions welcome! Please open an issue or pull request.

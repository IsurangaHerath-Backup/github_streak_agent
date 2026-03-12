"""
GitHub Streak Agent - Main Entry Point
Automatically maintains GitHub contribution streak by making daily commits.
"""

import os
import sys
import json
import signal
import argparse
from datetime import datetime
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from logger import setup_logger, HealthCheck
from scheduler import create_scheduler
from utils.git_handler import GitHandler


class GitHubStreakAgent:
    """Main agent class for maintaining GitHub contribution streak."""
    
    def __init__(self, config_path='config.json'):
        """
        Initialize the GitHub streak agent.
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.config = self._load_config()
        
        # Setup logger
        self.logger = setup_logger(self.config)
        self.logger.info("=" * 50)
        self.logger.info("GitHub Streak Agent starting...")
        self.logger.info("=" * 50)
        
        # Setup health check
        self.health_check = HealthCheck(
            self.config.get('health_check', {}),
            self.logger
        )
        
        # Setup Git handler
        self.git_handler = GitHandler(
            self.config.get('github', {}),
            self.logger
        )
        
        # Setup scheduler
        self.scheduler = create_scheduler(self.config, self.logger)
        self.scheduler.set_task_callback(self.execute_streak_update)
        
        # Track commits
        self.commits_today = 0
        self.last_run_date = None
        
        # Register signal handlers for graceful shutdown
        self._register_signal_handlers()
    
    def _load_config(self):
        """
        Load configuration from JSON file.
        
        Returns:
            Configuration dictionary
        """
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            config = json.load(f)
        
        return config
    
    def _register_signal_handlers(self):
        """Register signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}. Shutting down...")
            self.shutdown()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    def _generate_daily_update(self):
        """
        Generate daily update in the streak log file.
        
        Returns:
            Tuple of (file_path, commit_message)
        """
        commit_config = self.config.get('commit', {})
        
        file_path = commit_config.get('file', 'streak_log.txt')
        message_template = commit_config.get('message_template', 'Daily contribution update - {date}')
        append_format = commit_config.get('append_format', '[{timestamp}] Contribution streak maintained\n')
        
        # Generate timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        date_str = datetime.now().strftime('%Y-%m-%d')
        
        # Format commit message
        commit_message = message_template.format(
            date=date_str,
            timestamp=timestamp
        )
        
        # Create log entry
        log_entry = append_format.format(
            timestamp=timestamp,
            date=date_str
        )
        
        # Get repository path
        repo_path = self.git_handler.get_repo_path()
        
        # Write to file
        log_file_path = os.path.join(repo_path, file_path)
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(log_file_path), exist_ok=True)
        
        # Append to file or create new
        with open(log_file_path, 'a') as f:
            f.write(log_entry)
        
        self.logger.info(f"Generated daily update in {file_path}")
        
        return file_path, commit_message
    
    def execute_streak_update(self):
        """
        Execute the streak update: generate update and push to GitHub.
        
        Returns:
            True if successful, False otherwise
        """
        now = datetime.now()
        today_str = now.strftime('%Y-%m-%d')
        
        # Reset daily counter if it's a new day
        if self.last_run_date != today_str:
            self.commits_today = 0
            self.last_run_date = today_str
        
        self.logger.info(f"Executing streak update for {today_str}...")
        
        # Update health check
        self.health_check.update_health(
            status='running',
            last_run=now,
            next_run=self.scheduler.get_next_run_time(),
            commits_today=self.commits_today
        )
        
        # Check if already committed today
        if self.commits_today > 0:
            self.logger.info(f"Already made {self.commits_today} commit(s) today. Skipping.")
            return True
        
        try:
            # Generate daily update
            file_path, commit_message = self._generate_daily_update()
            
            # Get retry configuration
            retry_config = self.config.get('retry', {})
            max_attempts = retry_config.get('max_attempts', 3)
            delay_seconds = retry_config.get('delay_seconds', 60)
            
            # Execute Git cycle
            success = self.git_handler.execute_full_cycle(
                file_path=file_path,
                commit_message=commit_message,
                retry_count=max_attempts,
                retry_delay=delay_seconds
            )
            
            if success:
                self.commits_today += 1
                self.logger.info(f"Streak update completed successfully! Total commits today: {self.commits_today}")
                
                # Update health check
                self.health_check.update_health(
                    status='success',
                    last_run=now,
                    next_run=self.scheduler.get_next_run_time(),
                    commits_today=self.commits_today
                )
                
                return True
            else:
                self.logger.error("Streak update failed")
                
                # Update health check
                self.health_check.update_health(
                    status='error',
                    last_run=now,
                    next_run=self.scheduler.get_next_run_time(),
                    commits_today=self.commits_today
                )
                
                return False
                
        except Exception as e:
            self.logger.exception(f"Unexpected error during streak update: {e}")
            
            # Update health check
            self.health_check.update_health(
                status='error',
                last_run=now,
                next_run=self.scheduler.get_next_run_time(),
                commits_today=self.commits_today
            )
            
            return False
    
    def run(self, run_once=False):
        """
        Run the agent.
        
        Args:
            run_once: If True, run once and exit. Otherwise, run scheduler.
        """
        self.logger.info("Agent initialized successfully")
        
        # Print configuration summary
        self.logger.info(f"Repository: {self.config.get('github', {}).get('repo_url')}")
        self.logger.info(f"Branch: {self.config.get('github', {}).get('branch')}")
        self.logger.info(f"Commit file: {self.config.get('commit', {}).get('file')}")
        
        if run_once:
            self.logger.info("Running in single-shot mode...")
            self.execute_streak_update()
        else:
            self.logger.info("Starting scheduler...")
            self.scheduler.start()
            
            # Keep main thread alive
            try:
                while self.scheduler.is_running():
                    next_run = self.scheduler.get_next_run_time()
                    if next_run:
                        seconds = self.scheduler.get_next_run_seconds()
                        hours = seconds / 3600
                        self.logger.info(f"Agent running. Next update in {hours:.1f} hours ({next_run})")
                    time.sleep(3600)  # Log status every hour
            except KeyboardInterrupt:
                self.logger.info("Keyboard interrupt received")
                self.shutdown()
    
    def shutdown(self):
        """Clean shutdown of the agent."""
        self.logger.info("Shutting down agent...")
        
        if self.scheduler:
            self.scheduler.stop()
        
        self.health_check.update_health(
            status='stopped',
            last_run=datetime.now(),
            commits_today=self.commits_today
        )
        
        self.logger.info("Agent shutdown complete")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='GitHub Streak Agent')
    parser.add_argument(
        '-c', '--config',
        default='config.json',
        help='Path to configuration file (default: config.json)'
    )
    parser.add_argument(
        '--run-once',
        action='store_true',
        help='Run once and exit (for testing)'
    )
    parser.add_argument(
        '--test-simple',
        action='store_true',
        help='Use simple scheduler (for testing)'
    )
    
    args = parser.parse_args()
    
    # Change to script directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    try:
        # Create agent
        agent = GitHubStreakAgent(args.config)
        
        # Override scheduler if testing
        if args.test_simple:
            from scheduler import SimpleScheduler
            interval = agent.config.get('testing', {}).get('interval_hours', 24)
            agent.scheduler = SimpleScheduler(interval_hours=interval, logger=agent.logger)
            agent.scheduler.set_task_callback(agent.execute_streak_update)
        
        # Run agent
        agent.run(run_once=args.run_once)
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    import time
    main()

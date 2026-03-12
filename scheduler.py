"""
GitHub Streak Agent - Scheduler Module
Handles scheduling of daily streak maintenance with random timing.
"""

import time
import random
import threading
from datetime import datetime, timedelta
from datetime import time as dt_time
import os


class DailyScheduler:
    """Scheduler for running the agent daily at random times."""
    
    def __init__(self, config, logger):
        """
        Initialize the scheduler with configuration.
        
        Args:
            config: Dictionary containing scheduler configuration
            logger: AgentLogger instance
        """
        self.config = config
        self.logger = logger
        self.run_daily = config.get('run_daily', True)
        self.time_range = config.get('time_range', {'hour_min': 8, 'hour_max': 22})
        self.timezone = config.get('timezone', 'UTC')
        
        # Thread control
        self._stop_event = threading.Event()
        self._running = False
        self._next_run = None
        
        # Callbacks
        self.task_callback = None
    
    def set_task_callback(self, callback):
        """
        Set the callback function to execute.
        
        Args:
            callback: Function to call when scheduled time arrives
        """
        self.task_callback = callback
    
    def calculate_next_run_time(self):
        """
        Calculate the next run time with random hour within the configured range.
        
        Returns:
            datetime object representing next run time
        """
        now = datetime.now()
        
        # Get random hour within range
        hour_min = self.time_range.get('hour_min', 8)
        hour_max = self.time_range.get('hour_max', 22)
        random_hour = random.randint(hour_min, hour_max)
        random_minute = random.randint(0, 59)
        
        # Set next run time
        next_run = now.replace(hour=random_hour, minute=random_minute, second=0, microsecond=0)
        
        # If the calculated time is in the past, schedule for tomorrow
        if next_run <= now:
            next_run += timedelta(days=1)
        
        return next_run
    
    def calculate_delay_until_next_run(self):
        """
        Calculate the delay in seconds until the next scheduled run.
        
        Returns:
            Number of seconds until next run
        """
        now = datetime.now()
        
        if self._next_run is None:
            self._next_run = self.calculate_next_run_time()
        
        # If next run is in the past, recalculate
        if self._next_run <= now:
            self._next_run = self.calculate_next_run_time()
        
        delay = (self._next_run - now).total_seconds()
        return delay
    
    def run_once(self):
        """Execute the task once immediately."""
        self.logger.info("Running task immediately...")
        
        if self.task_callback:
            try:
                result = self.task_callback()
                if result:
                    self.logger.info("Task executed successfully")
                else:
                    self.logger.warning("Task execution returned False")
            except Exception as e:
                self.logger.error(f"Task execution failed: {e}")
        
        # Schedule next run
        self._next_run = self.calculate_next_run_time()
        self.logger.info(f"Next run scheduled for: {self._next_run}")
    
    def start(self):
        """Start the scheduler in a background thread."""
        if self._running:
            self.logger.warning("Scheduler is already running")
            return
        
        self._running = True
        self._stop_event.clear()
        
        # Calculate initial next run time
        self._next_run = self.calculate_next_run_time()
        self.logger.info(f"Scheduler started. Next run at: {self._next_run}")
        
        # Start background thread
        self._scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self._scheduler_thread.start()
    
    def stop(self):
        """Stop the scheduler."""
        self.logger.info("Stopping scheduler...")
        self._stop_event.set()
        self._running = False
        self.logger.info("Scheduler stopped")
    
    def _run_scheduler(self):
        """Main scheduler loop running in background thread."""
        while not self._stop_event.is_set():
            try:
                # Calculate delay until next run
                delay = self.calculate_delay_until_next_run()
                
                self.logger.debug(f"Waiting {delay:.0f} seconds until next run...")
                
                # Wait for the delay or stop event
                if self._stop_event.wait(timeout=delay):
                    # Stop event was set
                    break
                
                # Check if it's time to run (with small tolerance)
                now = datetime.now()
                if self._next_run and now >= self._next_run:
                    # Execute the task
                    self.logger.info(f"Executing scheduled task at {now}")
                    
                    if self.task_callback:
                        try:
                            result = self.task_callback()
                            if result:
                                self.logger.info("Scheduled task completed successfully")
                            else:
                                self.logger.warning("Scheduled task returned False")
                        except Exception as e:
                            self.logger.error(f"Scheduled task failed: {e}")
                    
                    # Calculate next run time
                    self._next_run = self.calculate_next_run_time()
                    self.logger.info(f"Next run scheduled for: {self._next_run}")
                
            except Exception as e:
                self.logger.error(f"Scheduler error: {e}")
                # Wait a bit before retrying
                time.sleep(60)
    
    def is_running(self):
        """
        Check if scheduler is running.
        
        Returns:
            True if running, False otherwise
        """
        return self._running
    
    def get_next_run_time(self):
        """
        Get the next scheduled run time.
        
        Returns:
            datetime object or None if not scheduled
        """
        return self._next_run
    
    def get_next_run_seconds(self):
        """
        Get seconds until next run.
        
        Returns:
            Number of seconds until next run
        """
        if self._next_run is None:
            return 0
        now = datetime.now()
        return max(0, (self._next_run - now).total_seconds())


class SimpleScheduler:
    """Simple scheduler that runs at fixed intervals for testing."""
    
    def __init__(self, interval_hours=24, logger=None):
        """
        Initialize simple scheduler.
        
        Args:
            interval_hours: Hours between runs
            logger: Logger instance
        """
        self.interval_hours = interval_hours
        self.logger = logger
        self._running = False
        self.task_callback = None
    
    def set_task_callback(self, callback):
        """Set the callback function."""
        self.task_callback = callback
    
    def start(self):
        """Start the simple scheduler."""
        self._running = True
        if self.logger:
            self.logger.info(f"Simple scheduler started (interval: {self.interval_hours}h)")
    
    def stop(self):
        """Stop the simple scheduler."""
        self._running = False
        if self.logger:
            self.logger.info("Simple scheduler stopped")
    
    def run_once(self):
        """Run the task once."""
        if self.task_callback:
            self.task_callback()


def create_scheduler(config, logger, use_simple=False):
    """
    Factory function to create scheduler.
    
    Args:
        config: Configuration dictionary
        logger: Logger instance
        use_simple: Use simple scheduler for testing
        
    Returns:
        Scheduler instance
    """
    if use_simple:
        interval = config.get('testing', {}).get('interval_hours', 24)
        return SimpleScheduler(interval_hours=interval, logger=logger)
    return DailyScheduler(config.get('scheduler', {}), logger)

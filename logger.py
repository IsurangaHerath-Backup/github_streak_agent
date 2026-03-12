"""
GitHub Streak Agent - Logging Module
Provides centralized logging functionality for the agent.
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime
import json


class AgentLogger:
    """Centralized logger for the GitHub streak agent."""
    
    def __init__(self, config):
        """
        Initialize the logger with configuration.
        
        Args:
            config: Dictionary containing logging configuration
        """
        self.config = config
        self.log_file = config.get('log_file', 'logs/agent.log')
        self.log_level = getattr(logging, config.get('log_level', 'INFO').upper())
        self.max_bytes = config.get('max_log_size_mb', 10) * 1024 * 1024
        self.backup_count = config.get('backup_count', 5)
        
        # Ensure log directory exists
        log_dir = os.path.dirname(self.log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger('GitHubStreakAgent')
        self.logger.setLevel(self.log_level)
        
        # Clear existing handlers
        self.logger.handlers = []
        
        # Create formatters
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        
        # File handler with rotation
        file_handler = RotatingFileHandler(
            self.log_file,
            maxBytes=self.max_bytes,
            backupCount=self.backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(self.log_level)
        file_handler.setFormatter(file_formatter)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(self.log_level)
        console_handler.setFormatter(console_formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def debug(self, message):
        """Log debug message."""
        self.logger.debug(message)
    
    def info(self, message):
        """Log info message."""
        self.logger.info(message)
    
    def warning(self, message):
        """Log warning message."""
        self.logger.warning(message)
    
    def error(self, message):
        """Log error message."""
        self.logger.error(message)
    
    def critical(self, message):
        """Log critical message."""
        self.logger.critical(message)
    
    def exception(self, message):
        """Log exception with traceback."""
        self.logger.exception(message)


class HealthCheck:
    """Health check system for the agent."""
    
    def __init__(self, config, logger):
        """
        Initialize health check.
        
        Args:
            config: Dictionary containing health check configuration
            logger: AgentLogger instance
        """
        self.config = config
        self.logger = logger
        self.enabled = config.get('enabled', True)
        self.health_file = config.get('health_file', 'logs/health.json')
        
        if self.enabled:
            health_dir = os.path.dirname(self.health_file)
            if health_dir and not os.path.exists(health_dir):
                os.makedirs(health_dir, exist_ok=True)
    
    def update_health(self, status, last_run=None, next_run=None, commits_today=0):
        """
        Update health status file.
        
        Args:
            status: Current status (running, success, error)
            last_run: Last execution timestamp
            next_run: Next scheduled execution timestamp
            commits_today: Number of commits made today
        """
        if not self.enabled:
            return
        
        health_data = {
            'status': status,
            'last_updated': datetime.now().isoformat(),
            'last_run': last_run.isoformat() if last_run else None,
            'next_run': next_run.isoformat() if next_run else None,
            'commits_today': commits_today,
            'agent_version': '1.0.0'
        }
        
        try:
            with open(self.health_file, 'w') as f:
                json.dump(health_data, f, indent=2)
            self.logger.debug(f"Health check updated: {status}")
        except Exception as e:
            self.logger.error(f"Failed to update health file: {e}")
    
    def get_health(self):
        """
        Get current health status.
        
        Returns:
            Dictionary containing health information
        """
        if not self.enabled or not os.path.exists(self.health_file):
            return {'status': 'unknown'}
        
        try:
            with open(self.health_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Failed to read health file: {e}")
            return {'status': 'error', 'error': str(e)}


def setup_logger(config):
    """
    Setup and return a logger instance.
    
    Args:
        config: Configuration dictionary
        
    Returns:
        AgentLogger instance
    """
    return AgentLogger(config.get('logging', {}))

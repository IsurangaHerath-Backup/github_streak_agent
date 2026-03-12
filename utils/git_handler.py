"""
GitHub Streak Agent - Git Handler Module
Handles all Git operations including authentication, commits, and pushes.
"""

import os
import subprocess
import time
from datetime import datetime
from pathlib import Path


class GitHandler:
    """Handles Git operations for the streak agent."""
    
    def __init__(self, config, logger):
        """
        Initialize Git handler with configuration.
        
        Args:
            config: Dictionary containing GitHub configuration
            logger: AgentLogger instance
        """
        self.config = config
        self.logger = logger
        self.repo_url = config.get('repo_url')
        self.branch = config.get('branch', 'main')
        self.username = config.get('username')
        self.email = config.get('email')
        self.pat = config.get('personal_access_token')
        
        # Store last commit date to avoid duplicate commits
        self.last_commit_date = None
        
        # Configure Git with credentials
        self._configure_git()
    
    def _configure_git(self):
        """Configure Git username and email."""
        try:
            # Set Git global config
            subprocess.run(
                ['git', 'config', '--global', 'user.name', self.username],
                capture_output=True,
                check=True,
                cwd=os.getcwd()
            )
            subprocess.run(
                ['git', 'config', '--global', 'user.email', self.email],
                capture_output=True,
                check=True,
                cwd=os.getcwd()
            )
            self.logger.info(f"Git configured with username: {self.username}")
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to configure Git: {e}")
            raise
    
    def _get_authenticated_url(self):
        """
        Get GitHub URL with embedded authentication token.
        
        Returns:
            Authenticated GitHub URL
        """
        # Parse the repo URL and embed the PAT
        # Format: https://USERNAME:TOKEN@github.com/USER/REPO.git
        if self.repo_url.startswith('https://'):
            # Remove 'https://' and add authentication
            url_without_protocol = self.repo_url.replace('https://', '')
            authenticated_url = f"https://x-access-token:{self.pat}@{url_without_protocol}"
            return authenticated_url
        return self.repo_url
    
    def clone_or_pull(self):
        """
        Clone repository if not exists, or pull latest changes.
        
        Returns:
            True if successful, False otherwise
        """
        repo_name = self._get_repo_name()
        
        if not os.path.exists(repo_name):
            self.logger.info(f"Repository not found. Cloning {self.repo_url}...")
            try:
                authenticated_url = self._get_authenticated_url()
                result = subprocess.run(
                    ['git', 'clone', authenticated_url, repo_name],
                    capture_output=True,
                    text=True,
                    check=True,
                    cwd=os.getcwd()
                )
                self.logger.info(f"Successfully cloned repository: {repo_name}")
                return True
            except subprocess.CalledProcessError as e:
                self.logger.error(f"Failed to clone repository: {e.stderr}")
                return False
        else:
            self.logger.info(f"Repository {repo_name} already exists. Pulling latest changes...")
            return self.pull()
    
    def pull(self):
        """
        Pull latest changes from remote.
        
        Returns:
            True if successful, False otherwise
        """
        repo_name = self._get_repo_name()
        repo_path = os.path.join(os.getcwd(), repo_name)
        
        try:
            authenticated_url = self._get_authenticated_url()
            result = subprocess.run(
                ['git', 'pull', authenticated_url, self.branch],
                capture_output=True,
                text=True,
                check=True,
                cwd=repo_path
            )
            self.logger.info(f"Successfully pulled latest changes: {result.stdout}")
            return True
        except subprocess.CalledProcessError as e:
            self.logger.warning(f"Failed to pull changes: {e.stderr}")
            # Continue anyway - might be nothing to pull or already up to date
            return True
    
    def add_and_commit(self, file_path, commit_message):
        """
        Add file and create a commit.
        
        Args:
            file_path: Path to file to commit
            commit_message: Commit message
            
        Returns:
            True if successful, False otherwise
        """
        repo_name = self._get_repo_name()
        repo_path = os.path.join(os.getcwd(), repo_name)
        
        # Check if file exists
        full_path = os.path.join(repo_path, file_path)
        if not os.path.exists(full_path):
            self.logger.warning(f"File {file_path} does not exist. Creating it...")
            # Create the file with initial content
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, 'w') as f:
                f.write(f"# Streak Log - Started {datetime.now().strftime('%Y-%m-%d')}\n")
        
        try:
            # Stage the file
            result = subprocess.run(
                ['git', 'add', '.'],
                capture_output=True,
                text=True,
                check=True,
                cwd=repo_path
            )
            self.logger.debug(f"Staged changes: {result.stdout}")
            
            # Create commit
            result = subprocess.run(
                ['git', 'commit', '-m', commit_message],
                capture_output=True,
                text=True,
                check=True,
                cwd=repo_path
            )
            self.logger.info(f"Successfully created commit: {commit_message}")
            self.last_commit_date = datetime.now().date()
            return True
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to add/commit: {e.stderr}")
            return False
    
    def push(self, retry_count=3, retry_delay=60):
        """
        Push commits to remote repository.
        
        Args:
            retry_count: Number of retry attempts
            retry_delay: Delay between retries in seconds
            
        Returns:
            True if successful, False otherwise
        """
        repo_name = self._get_repo_name()
        repo_path = os.path.join(os.getcwd(), repo_name)
        
        for attempt in range(retry_count):
            try:
                authenticated_url = self._get_authenticated_url()
                result = subprocess.run(
                    ['git', 'push', authenticated_url, self.branch],
                    capture_output=True,
                    text=True,
                    check=True,
                    cwd=repo_path
                )
                self.logger.info(f"Successfully pushed to {self.branch}: {result.stdout}")
                return True
                
            except subprocess.CalledProcessError as e:
                self.logger.warning(f"Push attempt {attempt + 1} failed: {e.stderr}")
                if attempt < retry_count - 1:
                    self.logger.info(f"Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                else:
                    self.logger.error(f"All {retry_count} push attempts failed")
                    return False
        
        return False
    
    def has_committed_today(self):
        """
        Check if a commit has already been made today.
        
        Returns:
            True if committed today, False otherwise
        """
        repo_name = self._get_repo_name()
        repo_path = os.path.join(os.getcwd(), repo_name)
        
        if not os.path.exists(repo_path):
            return False
        
        try:
            result = subprocess.run(
                ['git', 'log', '--since=midnight', '--format=%cd', '--date=short'],
                capture_output=True,
                text=True,
                cwd=repo_path
            )
            today = datetime.now().strftime('%Y-%m-%d')
            return today in result.stdout
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to check today's commits: {e}")
            return False
    
    def execute_full_cycle(self, file_path, commit_message, retry_count=3, retry_delay=60):
        """
        Execute the full git cycle: pull, add, commit, push.
        
        Args:
            file_path: Path to file to commit
            commit_message: Commit message
            retry_count: Number of push retry attempts
            retry_delay: Delay between retries
            
        Returns:
            True if successful, False otherwise
        """
        # First, pull latest changes
        if not self.clone_or_pull():
            self.logger.error("Failed to clone or pull repository")
            return False
        
        # Check if already committed today
        if self.has_committed_today():
            self.logger.info("Already committed today. Skipping.")
            return True
        
        # Add and commit
        if not self.add_and_commit(file_path, commit_message):
            self.logger.error("Failed to add and commit changes")
            return False
        
        # Push with retry
        if not self.push(retry_count, retry_delay):
            self.logger.error("Failed to push changes")
            return False
        
        return True
    
    def _get_repo_name(self):
        """
        Extract repository name from URL.
        
        Returns:
            Repository name
        """
        # Extract repo name from URL (remove .git suffix)
        repo_name = self.repo_url.split('/')[-1]
        if repo_name.endswith('.git'):
            repo_name = repo_name[:-4]
        return repo_name
    
    def get_repo_path(self):
        """
        Get the full path to the repository.
        
        Returns:
            Path to repository
        """
        repo_name = self._get_repo_name()
        return os.path.join(os.getcwd(), repo_name)

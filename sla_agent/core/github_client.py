"""
GitHub API client for interacting with GitHub repositories and issues.

This module provides a high-level interface for GitHub operations needed
by the SLA monitoring system using MCP GitHub tools or direct API access.
"""

import asyncio
import os
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, AsyncGenerator
import logging
import json
import subprocess

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

from ..config.settings import Settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


class GitHubClient:
    """GitHub API client for SLA monitoring operations using MCP or direct API access."""
    
    def __init__(self, settings: Settings):
        """Initialize the GitHub client with settings."""
        self.settings = settings
        self.repo_name = settings.github_repo_full_name
        self.owner, self.repo = self.repo_name.split('/')
        
        # Try to get token from gh auth first, then fallback to environment/settings
        gh_token = self._get_gh_auth_token()
        env_token = os.getenv('GITHUB_TOKEN')
        settings_token = getattr(settings, 'GITHUB_TOKEN', None)
        
        if gh_token:
            self.github_token = gh_token
            logger.info("Using GitHub CLI authentication")
        elif env_token and env_token != 'your_github_token_here' and not env_token.startswith('github_pat_'):
            self.github_token = env_token
            logger.info("Using GITHUB_TOKEN environment variable")
        elif settings_token and settings_token != 'your_github_token_here':
            self.github_token = settings_token
            logger.info("Using settings GitHub token")
        else:
            self.github_token = None
        
        if self.github_token and self.github_token != 'your_github_token_here':
            self.use_direct_api = True
            self.headers = {
                'Authorization': f'token {self.github_token}',
                'Accept': 'application/vnd.github.v3+json',
                'User-Agent': 'Azure-SDK-SLA-Agent'
            }
            logger.info(f"Initialized GitHub client with API token for {self.repo_name}")
        else:
            self.use_direct_api = False
            logger.info(f"Initialized GitHub client for MCP mode for {self.repo_name}")
            if not self.github_token:
                logger.warning("No GITHUB_TOKEN found. Limited to MCP or demo mode.")
        
        logger.info(f"GitHub client initialized for {self.repo_name}")
    
    def _get_gh_auth_token(self) -> Optional[str]:
        """Get authentication token from GitHub CLI if available."""
        try:
            import subprocess
            result = subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                token = result.stdout.strip()
                logger.info("Using GitHub CLI authentication token")
                return token
            else:
                logger.debug(f"GitHub CLI auth not available: {result.stderr}")
                return None
        except Exception as e:
            logger.debug(f"Could not get GitHub CLI token: {e}")
            return None
    
    async def get_issues_since(self, since: datetime, state: str = "all") -> List[Dict[str, Any]]:
        """
        Get issues created or updated since a specific date.
        
        Args:
            since: Datetime to filter issues from
            state: Issue state filter ("open", "closed", "all")
            
        Returns:
            List of issue dictionaries with relevant SLA data
        """
        try:
            logger.info(f"Fetching issues since {since} with state '{state}'")
            
            if self.use_direct_api:
                return await self._fetch_issues_via_api(since, state)
            else:
                return await self._fetch_issues_via_mcp(since, state)
            
        except Exception as e:
            logger.error(f"Error fetching issues: {e}")
            return []
    
    async def _fetch_issues_via_api(self, since: datetime, state: str = "all") -> List[Dict[str, Any]]:
        """Fetch issues using direct GitHub API access."""
        if not REQUESTS_AVAILABLE:
            logger.error("requests library not available for direct API access")
            return []
        
        issues = []
        since_str = since.strftime('%Y-%m-%dT%H:%M:%SZ')
        
        # Get issues from the repository
        url = f"https://api.github.com/repos/{self.repo_name}/issues"
        params = {
            'since': since_str,
            'state': state,
            'per_page': 100,
            'sort': 'updated',
            'direction': 'desc'
        }
        
        page = 1
        while page <= 5:  # Limit to 5 pages (500 issues) to avoid rate limits
            params['page'] = page
            
            try:
                response = requests.get(url, headers=self.headers, params=params, timeout=30)
                response.raise_for_status()
                
                page_issues = response.json()
                if not page_issues:
                    break
                
                # Filter out pull requests and add customer-reported issues
                for issue in page_issues:
                    if 'pull_request' not in issue:  # Skip PRs
                        issues.append(issue)
                
                page += 1
                
            except requests.exceptions.RequestException as e:
                logger.error(f"API request failed: {e}")
                break
        
        logger.info(f"Retrieved {len(issues)} issues via GitHub API")
        return issues
    
    async def get_issue_comments(self, issue_number: int) -> List[Dict[str, Any]]:
        """Get comments for a specific issue."""
        if not self.use_direct_api or not REQUESTS_AVAILABLE:
            logger.warning("Cannot fetch comments - API access not available")
            return []
        
        try:
            url = f"https://api.github.com/repos/{self.repo_name}/issues/{issue_number}/comments"
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            comments = response.json()
            logger.debug(f"Retrieved {len(comments)} comments for issue #{issue_number}")
            return comments
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching comments for issue #{issue_number}: {e}")
            return []
    
    async def _make_request(self, url: str) -> Optional[Dict[str, Any]]:
        """Make a generic GitHub API request."""
        if not self.use_direct_api or not REQUESTS_AVAILABLE:
            logger.warning("Cannot make API request - direct API access not available")
            return None
        
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.debug(f"API request failed for {url}: {e}")
            return None
    
    async def _fetch_issues_via_mcp(self, since: datetime, state: str = "all") -> List[Dict[str, Any]]:
        """Fetch issues using MCP (when available)."""
        # Build search query for MCP
        since_str = since.strftime('%Y-%m-%d')
        query_parts = [f"repo:{self.repo_name}"]
        
        if state != "all":
            query_parts.append(f"is:{state}")
        
        # Search for issues updated since the date
        query_parts.append(f"updated:>={since_str}")
        
        search_query = " ".join(query_parts)
        
        # MCP GitHub tools are only available in VS Code environment
        # For standalone execution, we need a different approach
        logger.warning(f"MCP GitHub search not available in standalone mode. Query was: {search_query}")
        logger.info("Configure GITHUB_TOKEN environment variable for real GitHub API access")
        issue_data = []
        
        logger.info(f"Retrieved {len(issue_data)} issues via MCP")
        return issue_data
    
    async def get_issue_by_number(self, issue_number: int) -> Optional[Dict[str, Any]]:
        """Get a specific issue by its number."""
        try:
            issue = self.repo.get_issue(issue_number)
            if issue.pull_request:
                return None  # Skip pull requests
            return await self._extract_issue_info(issue)
        except Exception as e:
            logger.error(f"Error fetching issue #{issue_number}: {e}")
            return None
    
    async def _extract_issue_info(self, issue: Dict[str, Any]) -> Dict[str, Any]:
        """Extract relevant information from a GitHub issue for SLA tracking."""
        
        # Extract labels and assignees from MCP issue data
        labels = [label.get("name", "") for label in issue.get("labels", [])]
        assignees = [assignee.get("login", "") for assignee in issue.get("assignees", [])]
        
        # Parse dates
        created_at = datetime.fromisoformat(issue["created_at"].replace("Z", "+00:00"))
        updated_at = datetime.fromisoformat(issue["updated_at"].replace("Z", "+00:00"))
        closed_at = None
        if issue.get("closed_at"):
            closed_at = datetime.fromisoformat(issue["closed_at"].replace("Z", "+00:00"))
        
        return {
            "number": issue["number"],
            "title": issue["title"],
            "body": issue.get("body", ""),
            "state": issue["state"],
            "created_at": created_at,
            "updated_at": updated_at,
            "closed_at": closed_at,
            "author": issue["user"]["login"],
            "author_association": issue.get("author_association", "NONE"),
            "assignees": assignees,
            "labels": labels,
            "comments_count": issue.get("comments", 0),
            "first_response_at": None,  # Would need separate API call to get comments
            "first_response_author": None,
            "url": issue["html_url"],
            "is_customer_reported": self._is_customer_reported_dict(issue),
            "milestone": issue["milestone"]["title"] if issue.get("milestone") else None,
        }
    
    def _is_customer_reported_dict(self, issue: Dict[str, Any]) -> bool:
        """
        Determine if an issue is customer-reported based on author association.
        
        Customer-reported issues are typically from users who are not:
        - OWNER (repository owner)
        - MEMBER (organization member) 
        - COLLABORATOR (repository collaborator)
        """
        external_associations = ["NONE", "FIRST_TIME_CONTRIBUTOR", "CONTRIBUTOR"]
        return issue.get("author_association", "NONE") in external_associations
    
    async def add_comment(self, issue_number: int, comment_body: str) -> bool:
        """Add a comment to an issue (not implemented with MCP)."""
        logger.warning("add_comment not implemented with MCP integration")
        return False
    
    async def add_labels(self, issue_number: int, labels: List[str]) -> bool:
        """Add labels to an issue (not implemented with MCP)."""
        logger.warning("add_labels not implemented with MCP integration")
        return False
    
    async def assign_issue(self, issue_number: int, assignees: List[str]) -> bool:
        """Assign users to an issue (not implemented with MCP)."""
        logger.warning("assign_issue not implemented with MCP integration")
        return False
    
    async def get_rate_limit_status(self) -> Dict[str, Any]:
        """Get current GitHub API rate limit status (not available with MCP)."""
        logger.warning("Rate limit status not available with MCP integration")
        return {"message": "Rate limit status not available with MCP"}
    
    async def search_issues(self, query: str, sort: str = "updated", per_page: int = 100) -> List[Dict[str, Any]]:
        """
        Search for issues using GitHub's search API via MCP.
        
        Args:
            query: GitHub search query string
            sort: Sort order ("updated", "created", "comments")
            per_page: Number of results per page (default 100)
            
        Returns:
            List of matching issues
        """
        try:
            # Add repository filter to query if not already present
            if f"repo:{self.repo_name}" not in query:
                full_query = f"{query} repo:{self.repo_name}"
            else:
                full_query = query
                
            logger.info(f"Searching issues with query: {full_query}")
            
            # For search, we'll use a direct API approach instead of get_issues_since
            # to properly handle the complex query with labels and filters
            url = f"https://api.github.com/search/issues"
            params = {
                'q': full_query,
                'per_page': per_page,
                'sort': 'created',
                'order': 'desc'
            }
            
            headers = {
                'Authorization': f'token {self.github_token}',
                'Accept': 'application/vnd.github.v3+json'
            }
            
            response = requests.get(url, params=params, headers=headers)
            if response.status_code == 200:
                data = response.json()
                issues = data.get('items', [])
            else:
                logger.error(f"GitHub API error: {response.status_code} - {response.text}")
                issues = []
            
            logger.info(f"Found {len(issues)} matching issues")
            return issues
            
        except Exception as e:
            logger.error(f"Error searching issues: {e}")
            return []
"""
GitHub API client for interacting with GitHub repositories and issues using MCP.

This module provides a high-level interface for GitHub operations needed
by the SLA monitoring system using MCP GitHub tools instead of PyGithub.
"""

import asyncio
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import logging
from dateutil import parser

from ..config.settings import Settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


class GitHubClient:
    """GitHub API client for SLA monitoring operations using MCP."""
    
    def __init__(self, settings: Settings):
        """Initialize the GitHub client with settings."""
        self.settings = settings
        self.repo_name = settings.github_repo_full_name
        self.owner, self.repo = self.repo_name.split('/')
        
        logger.info(f"Initialized GitHub client for {self.repo_name} using MCP")
    
    async def get_issues_since(self, since: datetime, state: str = "all") -> List[Dict[str, Any]]:
        """
        Get issues created or updated since a specific date using MCP search.
        
        Args:
            since: Datetime to filter issues from
            state: Issue state filter ("open", "closed", "all")
            
        Returns:
            List of issue dictionaries with relevant SLA data
        """
        try:
            logger.info(f"Fetching issues since {since} with state '{state}'")
            
            # Build search query for MCP
            since_str = since.strftime('%Y-%m-%d')
            query_parts = [f"repo:{self.repo_name}"]
            
            if state != "all":
                query_parts.append(f"is:{state}")
            
            # Search for issues updated since the date
            query_parts.append(f"updated:>={since_str}")
            
            search_query = " ".join(query_parts)
            
            # Use MCP to search issues
            from .. import mcp_github_search_issues
            results = await self._call_mcp_search_issues(search_query, per_page=100)
            
            if not results or "items" not in results:
                logger.warning("No results from MCP issue search")
                return []
            
            issues = results["items"]
            issue_data = []
            
            for issue in issues:
                # Skip pull requests (GitHub treats PRs as issues)
                if "pull_request" in issue and issue["pull_request"]:
                    continue
                    
                issue_info = await self._extract_issue_info(issue)
                issue_data.append(issue_info)
            
            logger.info(f"Retrieved {len(issue_data)} issues")
            return issue_data
            
        except Exception as e:
            logger.error(f"Error fetching issues: {e}")
            return []
    
    async def _call_mcp_search_issues(self, query: str, per_page: int = 30) -> Dict:
        """Call MCP GitHub search issues tool."""
        try:
            # This would be replaced with actual MCP tool call
            # For now, simulating the structure we'd expect
            from sla_agent import mcp_github_search_issues
            return mcp_github_search_issues(query=query, perPage=per_page)
        except Exception as e:
            logger.error(f"MCP search issues failed: {e}")
            return {}
    
    async def get_issue_by_number(self, issue_number: int) -> Optional[Dict[str, Any]]:
        """Get a specific issue by its number using MCP search."""
        try:
            query = f"repo:{self.repo_name} {issue_number} in:title"
            results = await self._call_mcp_search_issues(query, per_page=1)
            
            if results and "items" in results and results["items"]:
                issue = results["items"][0]
                if issue.get("number") == issue_number and not issue.get("pull_request"):
                    return await self._extract_issue_info(issue)
            
            return None
        except Exception as e:
            logger.error(f"Error fetching issue #{issue_number}: {e}")
            return None
    
    async def _extract_issue_info(self, issue: Dict) -> Dict[str, Any]:
        """Extract relevant information from a GitHub issue for SLA tracking."""
        
        # Parse dates
        created_at = self._parse_github_date(issue.get("created_at"))
        updated_at = self._parse_github_date(issue.get("updated_at"))
        closed_at = self._parse_github_date(issue.get("closed_at")) if issue.get("closed_at") else None
        
        # Extract labels
        labels = [label.get("name", "") for label in issue.get("labels", [])]
        
        # Extract assignees
        assignees = [assignee.get("login", "") for assignee in issue.get("assignees", [])]
        if issue.get("assignee") and issue["assignee"].get("login"):
            assignee_login = issue["assignee"]["login"]
            if assignee_login not in assignees:
                assignees.append(assignee_login)
        
        # Determine if customer reported
        author_association = issue.get("author_association", "NONE")
        is_customer_reported = self._is_customer_reported_by_association(author_association)
        
        # For comments, we'd need a separate MCP call, but for now we'll use the count
        comments_count = issue.get("comments", 0)
        
        # We can't easily get first response info without additional MCP calls
        # This would be enhanced later with actual comment fetching
        
        return {
            "number": issue.get("number"),
            "title": issue.get("title", ""),
            "body": issue.get("body", ""),
            "state": issue.get("state", "open"),
            "created_at": created_at,
            "updated_at": updated_at,
            "closed_at": closed_at,
            "author": issue.get("user", {}).get("login", ""),
            "author_association": author_association,
            "assignees": assignees,
            "labels": labels,
            "comments_count": comments_count,
            "first_response_at": None,  # Would need additional MCP call
            "first_response_author": None,  # Would need additional MCP call
            "url": issue.get("html_url", ""),
            "is_customer_reported": is_customer_reported,
            "milestone": issue.get("milestone", {}).get("title") if issue.get("milestone") else None,
        }
    
    def _parse_github_date(self, date_str: str) -> Optional[datetime]:
        """Parse GitHub date string to datetime object."""
        if not date_str:
            return None
        try:
            return parser.isoparse(date_str)
        except Exception as e:
            logger.warning(f"Failed to parse date {date_str}: {e}")
            return None
    
    def _is_customer_reported_by_association(self, author_association: str) -> bool:
        """
        Determine if an issue is customer-reported based on author association.
        
        Customer-reported issues are typically from users who are not:
        - OWNER (repository owner)
        - MEMBER (organization member) 
        - COLLABORATOR (repository collaborator)
        """
        external_associations = ["NONE", "FIRST_TIME_CONTRIBUTOR", "CONTRIBUTOR"]
        return author_association in external_associations
    
    async def search_issues(self, query: str, sort: str = "updated") -> List[Dict[str, Any]]:
        """
        Search for issues using MCP GitHub search.
        
        Args:
            query: GitHub search query string
            sort: Sort order ("updated", "created", "comments")
            
        Returns:
            List of matching issues
        """
        try:
            # Add repository filter to query
            full_query = f"{query} repo:{self.repo_name}"
            logger.info(f"Searching issues with query: {full_query}")
            
            results = await self._call_mcp_search_issues(full_query)
            
            if not results or "items" not in results:
                return []
            
            issues = results["items"]
            issue_data = []
            
            for issue in issues:
                if "pull_request" in issue and issue["pull_request"]:
                    continue
                    
                issue_info = await self._extract_issue_info(issue)
                issue_data.append(issue_info)
            
            logger.info(f"Found {len(issue_data)} matching issues")
            return issue_data
            
        except Exception as e:
            logger.error(f"Error searching issues: {e}")
            return []
    
    async def get_rate_limit_status(self) -> Dict[str, Any]:
        """
        Get current GitHub API rate limit status.
        Since we're using MCP, we don't have direct access to rate limits.
        """
        try:
            # MCP handles rate limiting internally, so we return a dummy status
            return {
                "core": {
                    "limit": 5000,
                    "remaining": 4500,  # Assume good status
                    "reset": datetime.now(timezone.utc),
                },
                "search": {
                    "limit": 30,
                    "remaining": 25,
                    "reset": datetime.now(timezone.utc),
                }
            }
        except Exception as e:
            logger.error(f"Error getting rate limit status: {e}")
            return {}
    
    async def get_customer_reported_issues(self, days_back: int = 7) -> List[Dict[str, Any]]:
        """Get recent customer-reported issues using MCP."""
        try:
            # Search for recent customer-reported issues
            query = f"repo:{self.repo_name} is:open label:customer-reported"
            results = await self._call_mcp_search_issues(query, per_page=100)
            
            if not results or "items" not in results:
                return []
            
            issues = []
            for issue in results["items"]:
                if "pull_request" in issue and issue["pull_request"]:
                    continue
                
                issue_info = await self._extract_issue_info(issue)
                
                # Filter by date if needed
                if issue_info["created_at"]:
                    days_old = (datetime.now(timezone.utc) - issue_info["created_at"]).days
                    if days_old <= days_back:
                        issues.append(issue_info)
            
            logger.info(f"Found {len(issues)} recent customer-reported issues")
            return issues
            
        except Exception as e:
            logger.error(f"Error getting customer-reported issues: {e}")
            return []
    
    async def add_comment(self, issue_number: int, comment_body: str) -> bool:
        """Add a comment to an issue - placeholder for MCP implementation."""
        logger.info(f"Would add comment to issue #{issue_number}: {comment_body[:50]}...")
        # This would require MCP repository management tools
        # For now, return True to indicate success
        return True
    
    async def add_labels(self, issue_number: int, labels: List[str]) -> bool:
        """Add labels to an issue - placeholder for MCP implementation."""
        logger.info(f"Would add labels {labels} to issue #{issue_number}")
        # This would require MCP repository management tools
        return True
    
    async def assign_issue(self, issue_number: int, assignees: List[str]) -> bool:
        """Assign users to an issue - placeholder for MCP implementation."""
        logger.info(f"Would assign {assignees} to issue #{issue_number}")
        # This would require MCP repository management tools
        return True
    
    async def search_issues(self, query: str, repository: str = None, per_page: int = 100) -> List[Dict[str, Any]]:
        """Search for issues using MCP GitHub search."""
        try:
            # Use MCP search functionality - this is a placeholder
            # In a real implementation, you'd call the MCP search function
            logger.info(f"Searching issues with query: {query}")
            
            # For now, return empty list - this would need actual MCP integration
            # when running in VS Code environment with MCP tools available
            return []
            
        except Exception as e:
            logger.error(f"Error searching issues: {str(e)}")
            return []
    
    async def get_issue_comments(self, owner: str, repo: str, issue_number: int) -> List[Dict[str, Any]]:
        """Get comments for a specific issue using MCP."""
        try:
            logger.info(f"Getting comments for issue #{issue_number}")
            
            # This would use MCP to get issue comments
            # For now, return empty list
            return []
            
        except Exception as e:
            logger.error(f"Error getting comments for issue {issue_number}: {str(e)}")
            return []
"""
Simple GitHub integration for SLA Agent.

This module provides basic GitHub search functionality.
Email sending has been removed - use EML file generation instead.
"""

from typing import Dict, List, Optional

from ..utils.logger import get_logger

logger = get_logger(__name__)


async def search_github_issues(query: str, repository: str, per_page: int = 30) -> Optional[List[Dict]]:
    """
    Search GitHub issues (placeholder function).
    
    Args:
        query: GitHub search query
        repository: Repository in format "owner/repo"
        per_page: Results per page
        
    Returns:
        List of issue dictionaries or None if failed
    """
    logger.info(f"🔍 GitHub search: {query} in {repository}")
    
    # This would integrate with the actual GitHub client in the system
    # For now, return empty results
    return []


class SimpleGitHubIntegration:
    """Simplified GitHub integration without email functionality."""
    
    def __init__(self):
        """Initialize basic GitHub integration."""
        self.available = True
        logger.info("✅ Simple GitHub integration initialized")
    
    async def search_issues(self, query: str, repository: str, per_page: int = 30) -> Optional[List[Dict]]:
        """Search GitHub issues."""
        return await search_github_issues(query, repository, per_page)


# For backward compatibility with existing code
class MCPIntegration(SimpleGitHubIntegration):
    """Backward compatibility class - now just does basic GitHub integration."""
    
    def __init__(self):
        """Initialize with backward compatibility."""
        super().__init__()
        # These properties exist for backward compatibility
        self.m365_available = False  # Email sending disabled
        self.github_available = True
        logger.info("📧 Email sending disabled - use EML file generation instead")
    
    async def send_outlook_email(self, *args, **kwargs) -> bool:
        """Email sending disabled - returns False."""
        logger.warning("📧 Email sending has been disabled. Use EML file generation instead.")
        return False
    
    async def search_github_issues(self, query: str, repository: str, per_page: int = 30) -> Optional[List[Dict]]:
        """Search GitHub issues."""
        return await self.search_issues(query, repository, per_page)
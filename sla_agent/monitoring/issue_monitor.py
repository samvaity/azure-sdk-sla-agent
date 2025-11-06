"""
Issue monitoring system for continuous SLA tracking.

This module provides real-time monitoring of GitHub issues and 
automated notifications for SLA-related events.
"""

import asyncio
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional, Set
import logging

from ..core.github_client import GitHubClient
from ..core.sla_calculator import SLACalculator
from ..reporting.email_notifier import EmailNotifier
from ..data.database import DatabaseManager
from ..config.settings import Settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


class IssueMonitor:
    """Monitors GitHub issues for SLA compliance and sends notifications."""
    
    def __init__(self, settings: Settings):
        """Initialize the issue monitor."""
        self.settings = settings
        self.github_client = GitHubClient(settings)
        self.sla_calculator = SLACalculator(settings)
        self.email_notifier = EmailNotifier(settings)
        self.db_manager = DatabaseManager(settings)
        
        # Tracking state
        self.last_check_time: Optional[datetime] = None
        self.monitored_issues: Set[int] = set()
        self.is_running = False
    
    async def start_monitoring(self) -> None:
        """Start the continuous monitoring process."""
        logger.info("Starting SLA issue monitoring...")
        self.is_running = True
        
        # Initialize database
        await self.db_manager.initialize()
        
        # Load last check time from database
        self.last_check_time = await self.db_manager.get_last_check_time()
        if not self.last_check_time:
            # If no previous check, start from 24 hours ago
            self.last_check_time = datetime.now(timezone.utc) - timedelta(hours=24)
        
        logger.info(f"Resuming monitoring from {self.last_check_time}")
        
        try:
            while self.is_running:
                await self._monitor_cycle()
                
                # Wait for the next monitoring interval
                wait_seconds = self.settings.MONITOR_INTERVAL_MINUTES * 60
                logger.info(f"Waiting {wait_seconds} seconds until next monitoring cycle")
                await asyncio.sleep(wait_seconds)
                
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
        except Exception as e:
            logger.error(f"Monitoring error: {e}")
            raise
        finally:
            self.is_running = False
            await self.db_manager.close()
    
    async def stop_monitoring(self) -> None:
        """Stop the monitoring process."""
        logger.info("Stopping SLA monitoring...")
        self.is_running = False
    
    async def _monitor_cycle(self) -> None:
        """Execute one monitoring cycle."""
        cycle_start = datetime.now(timezone.utc)
        logger.info(f"Starting monitoring cycle at {cycle_start}")
        
        try:
            # Check for new or updated issues
            await self._check_new_issues()
            
            # Check for approaching deadlines
            await self._check_approaching_deadlines()
            
            # Check for overdue issues
            await self._check_overdue_issues()
            
            # Update database with cycle completion
            await self.db_manager.update_last_check_time(cycle_start)
            self.last_check_time = cycle_start
            
            logger.info("Monitoring cycle completed successfully")
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            # Continue monitoring even if one cycle fails
    
    async def _check_new_issues(self) -> None:
        """Check for new or updated issues since last check."""
        logger.info("Checking for new/updated issues...")
        
        try:
            # Get issues updated since last check
            issues = await self.github_client.get_issues_since(
                since=self.last_check_time,
                state="all"
            )
            
            new_customer_issues = []
            
            for issue_data in issues:
                issue_number = issue_data["number"]
                
                # Store/update issue in database
                await self.db_manager.store_issue(issue_data)
                
                # Check if this is a new customer-reported issue
                if (issue_number not in self.monitored_issues and 
                    issue_data.get("is_customer_reported", False) and
                    issue_data.get("state") == "open"):
                    
                    new_customer_issues.append(issue_data)
                    self.monitored_issues.add(issue_number)
            
            # Send notifications for new customer issues
            if new_customer_issues:
                await self._notify_new_customer_issues(new_customer_issues)
            
            logger.info(f"Processed {len(issues)} issues, {len(new_customer_issues)} new customer issues")
            
        except Exception as e:
            logger.error(f"Error checking new issues: {e}")
    
    async def _check_approaching_deadlines(self) -> None:
        """Check for issues with approaching SLA deadlines."""
        logger.info("Checking for approaching deadlines...")
        
        try:
            # Get all open issues from database
            open_issues = await self.db_manager.get_open_issues()
            
            # Find issues with deadlines in next 1-2 days
            approaching_deadlines = self.sla_calculator.get_upcoming_deadlines(
                open_issues, days_ahead=2
            )
            
            # Filter for issues approaching deadline (not overdue)
            approaching_soon = [
                deadline for deadline in approaching_deadlines
                if not deadline.is_overdue and deadline.days_remaining <= 1
            ]
            
            if approaching_soon:
                await self._notify_approaching_deadlines(approaching_soon)
            
            logger.info(f"Found {len(approaching_soon)} issues with approaching deadlines")
            
        except Exception as e:
            logger.error(f"Error checking approaching deadlines: {e}")
    
    async def _check_overdue_issues(self) -> None:
        """Check for overdue issues and send escalation notifications."""
        logger.info("Checking for overdue issues...")
        
        try:
            # Get all open issues
            open_issues = await self.db_manager.get_open_issues()
            
            # Find overdue issues
            overdue_issues = self.sla_calculator.get_overdue_issues(open_issues)
            
            if overdue_issues:
                await self._notify_overdue_issues(overdue_issues)
            
            logger.info(f"Found {len(overdue_issues)} overdue issues")
            
        except Exception as e:
            logger.error(f"Error checking overdue issues: {e}")
    
    async def _notify_new_customer_issues(self, issues: List[Dict]) -> None:
        """Send notifications for new customer-reported issues."""
        logger.info(f"Sending notifications for {len(issues)} new customer issues")
        
        # Group issues by assignee or send to default notification list
        notification_groups = self._group_issues_by_assignee(issues)
        
        for recipients, grouped_issues in notification_groups.items():
            subject = f"New Customer Issues - SLA Tracking ({len(grouped_issues)} issues)"
            
            await self.email_notifier.send_new_issues_notification(
                recipients=recipients,
                issues=grouped_issues,
                subject=subject
            )
    
    async def _notify_approaching_deadlines(self, deadlines) -> None:
        """Send notifications for approaching deadlines."""
        logger.info(f"Sending deadline notifications for {len(deadlines)} issues")
        
        # Group by assignee
        deadline_groups = {}
        for deadline in deadlines:
            assignees = tuple(deadline.assignees) if deadline.assignees else ("unassigned",)
            
            if assignees not in deadline_groups:
                deadline_groups[assignees] = []
            deadline_groups[assignees].append(deadline)
        
        for assignees, grouped_deadlines in deadline_groups.items():
            recipients = list(assignees) if assignees != ("unassigned",) else self.settings.notification_email_list
            subject = f"SLA Deadlines Approaching - Action Required ({len(grouped_deadlines)} issues)"
            
            await self.email_notifier.send_deadline_notification(
                recipients=recipients,
                deadlines=grouped_deadlines,
                subject=subject
            )
    
    async def _notify_overdue_issues(self, overdue_issues) -> None:
        """Send escalation notifications for overdue issues."""
        logger.info(f"Sending overdue notifications for {len(overdue_issues)} issues")
        
        # Send to management/escalation list for overdue issues
        recipients = self.settings.notification_email_list
        subject = f"URGENT: SLA Deadlines Missed - Escalation Required ({len(overdue_issues)} issues)"
        
        await self.email_notifier.send_overdue_notification(
            recipients=recipients,
            overdue_issues=overdue_issues,
            subject=subject
        )
    
    def _group_issues_by_assignee(self, issues: List[Dict]) -> Dict[tuple, List[Dict]]:
        """Group issues by their assignees for targeted notifications."""
        groups = {}
        
        for issue in issues:
            assignees = tuple(issue.get("assignees", []))
            
            # If no assignees, use default notification list
            if not assignees:
                assignees = tuple(self.settings.notification_email_list)
            
            if assignees not in groups:
                groups[assignees] = []
            groups[assignees].append(issue)
        
        return groups
    
    async def perform_health_check(self) -> Dict:
        """Perform a health check of the monitoring system."""
        logger.info("Performing monitoring system health check")
        
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "last_check": self.last_check_time.isoformat() if self.last_check_time else None,
            "is_running": self.is_running,
            "monitored_issues_count": len(self.monitored_issues),
            "components": {}
        }
        
        try:
            # Check GitHub API connectivity
            rate_limit = await self.github_client.get_rate_limit_status()
            health_status["components"]["github_api"] = {
                "status": "healthy" if rate_limit else "unhealthy",
                "rate_limit": rate_limit
            }
            
            # Check database connectivity
            db_healthy = await self.db_manager.health_check()
            health_status["components"]["database"] = {
                "status": "healthy" if db_healthy else "unhealthy"
            }
            
            # Check email service
            email_healthy = await self.email_notifier.test_connection()
            health_status["components"]["email"] = {
                "status": "healthy" if email_healthy else "unhealthy"
            }
            
        except Exception as e:
            health_status["status"] = "unhealthy"
            health_status["error"] = str(e)
            logger.error(f"Health check failed: {e}")
        
        return health_status
    
    async def generate_monitoring_report(self) -> Dict:
        """Generate a summary report of monitoring activities."""
        logger.info("Generating monitoring report")
        
        try:
            # Get statistics from database
            stats = await self.db_manager.get_monitoring_statistics()
            
            # Get current open issues
            open_issues = await self.db_manager.get_open_issues()
            
            # Calculate current SLA metrics
            current_month = datetime.now().month
            current_year = datetime.now().year
            current_metrics = self.sla_calculator.calculate_monthly_sla_metrics(
                open_issues, current_month, current_year
            )
            
            # Get approaching deadlines
            upcoming_deadlines = self.sla_calculator.get_upcoming_deadlines(
                open_issues, days_ahead=7
            )
            
            report = {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "monitoring_status": {
                    "is_running": self.is_running,
                    "last_check": self.last_check_time.isoformat() if self.last_check_time else None,
                    "monitored_issues": len(self.monitored_issues)
                },
                "current_sla_metrics": current_metrics.to_dict(),
                "upcoming_deadlines": len(upcoming_deadlines),
                "overdue_issues": len([d for d in upcoming_deadlines if d.is_overdue]),
                "database_statistics": stats
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating monitoring report: {e}")
            return {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "error": str(e)
            }
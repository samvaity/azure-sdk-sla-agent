"""
Daily SLA Monitor - Real-time monitoring for SLA compliance.

This module monitors GitHub issues daily for SLA violations and near-violations,
sending alerts for issues that need immediate attention.
"""

import asyncio
import json
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

try:
    # Try MCP functions if available (VS Code environment)
    from ..core.github_client_mcp import GitHubClientMCP
    MCP_AVAILABLE = True
except ImportError:
    # Fallback to regular GitHub client
    from ..core.github_client import GitHubClient
    MCP_AVAILABLE = False

from ..core.sla_calculator import SLACalculator, IssueDeadline
from ..core.business_days import BusinessDaysCalculator
from ..core.issue_classifier import IssueClassifier, IssueType
from ..reporting.eml_report_generator import EMLReportGenerator
from ..utils.logger import get_logger
from ..utils.alias_mapper import AliasMapper
from ..config.settings import Settings

logger = get_logger(__name__)


@dataclass
class SLAAlert:
    """Alert for SLA compliance issues."""
    issue_number: int
    title: str
    url: str
    alert_type: str  # 'breach', 'near_breach', 'warning'
    sla_metric: str  # 'fqr', 'question_resolution', 'bug_resolution'
    days_overdue: int
    days_until_breach: int
    assignees: List[str]
    created_at: datetime
    priority: str
    labels: List[str]
    author: str


class DailySLAMonitor:
    """Daily SLA monitoring and alerting system."""
    
    def __init__(self, settings: Settings):
        """Initialize the daily SLA monitor."""
        self.settings = settings
        self.sla_calculator = SLACalculator(settings)
        self.business_days = BusinessDaysCalculator(settings)
        self.classifier = IssueClassifier()
        self.eml_generator = EMLReportGenerator(settings)
        self.alias_mapper = AliasMapper("github_alias_mapping.json")
        
        # Initialize GitHub client based on availability
        if MCP_AVAILABLE:
            logger.info("Using MCP GitHub client for real-time data")
            self.github_client = GitHubClientMCP(settings)
        else:
            logger.info("Using standard GitHub client")
            self.github_client = GitHubClient(settings)
        
        # SLA thresholds (in business days)
        self.fqr_deadline = 3  # First Quality Response - 3 business days
        self.question_deadline = 30  # Question Resolution - 30 calendar days
        self.bug_deadline = 90  # Bug Resolution - 90 calendar days
        
        # Alert thresholds (days before breach to send warning)
        self.warning_threshold = 2  # Send warning 2 days before breach
        
        # SDK filtering configuration - dynamic owner type from settings
        self._owner = getattr(settings, 'ISSUE_OWNER_TYPE', "SDK")  # Can be "SDK", "Service", "CXP", or empty
        logger.info(f"Issue filtering configured for owner type: '{self._owner}'") 
    
    async def run_daily_check(self) -> List[SLAAlert]:
        """Run the daily SLA compliance check."""
        logger.info("Starting daily SLA compliance check...")
        
        try:
            # Fetch recent issues that could have SLA concerns
            issues = await self._fetch_monitored_issues()
            logger.info(f"Fetched {len(issues)} issues for SLA monitoring")
            
            # Check each issue for SLA compliance
            alerts = []
            for issue in issues:
                issue_alerts = await self._check_issue_sla_compliance(issue)
                alerts.extend(issue_alerts)
            
            # Sort alerts by priority (breaches first, then near-breaches)
            alerts.sort(key=lambda x: (
                0 if x.alert_type == 'breach' else 
                1 if x.alert_type == 'near_breach' else 2,
                x.days_overdue if x.days_overdue > 0 else -x.days_until_breach
            ))
            
            logger.info(f"Found {len(alerts)} SLA alerts")
            
            # Send daily report if there are alerts
            if alerts:
                await self._send_daily_alert_report(alerts)
            else:
                logger.info("No SLA alerts found - all issues are compliant!")
            
            return alerts
            
        except Exception as e:
            logger.error(f"Error during daily SLA check: {str(e)}")
            raise
    
    async def _fetch_monitored_issues(self) -> List[Dict]:
        """Fetch issues that need SLA monitoring."""
        all_issues = []
        
        try:
            if MCP_AVAILABLE:
                # Use MCP to get real-time data - fetch all customer-reported issues
                # then apply SDK-specific filtering afterward
                
                # Get open customer-reported issues
                open_issues = await self.github_client.search_issues(
                    query="is:open label:customer-reported",
                    repository=self.settings.GITHUB_REPOSITORY,
                    per_page=100
                )
                all_issues.extend(open_issues)
                
                # Get recently closed issues (for resolution tracking)
                recently_closed = await self.github_client.search_issues(
                    query=f"is:closed label:customer-reported closed:>{(datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')}",
                    repository=self.settings.GITHUB_REPOSITORY,
                    per_page=50
                )
                all_issues.extend(recently_closed)
                
            else:
                # Fallback to standard client
                since_date = datetime.now() - timedelta(days=30)
                all_issues = await self.github_client.get_issues_since(since_date)
            
            # Filter for SDK-related issues using dynamic owner logic
            sdk_issues = [
                issue for issue in all_issues 
                if self._is_sdk_related_issue(issue)
            ]
            
            return sdk_issues
            
        except Exception as e:
            logger.error(f"Error fetching monitored issues: {str(e)}")
            return []
    
    def _is_sdk_related_issue(self, issue: Dict) -> bool:
        """
        Check if issue is SDK-related based on dynamic owner filtering logic.
        
        Implements KQL-style filtering with customer-reported requirement:
        let _owner = dynamic(['SDK']);
        where Labels has("customer-reported") and (isempty(_owner) or 
        iff(_owner=="Service", Labels has("Service Attention"), 
        iff(_owner=="CXP", Labels has("CXP Attention"), 
        Labels !has("Service Attention") and Labels !has("CXP Attention"))))
        """
        labels = [label.get('name', '') for label in issue.get('labels', [])]
        issue_number = issue.get('number', 'Unknown')
        
        # First check: must be customer-reported
        is_customer_reported = "customer-reported" in labels
        if not is_customer_reported:
            logger.info(f"Issue #{issue_number}: EXCLUDED (not customer-reported) - Labels: {labels}")
            return False
        
        # Second check: exclude feature requests from SLA monitoring
        is_feature_request = "feature-request" in labels
        if is_feature_request:
            logger.info(f"Issue #{issue_number}: EXCLUDED (feature-request) - Labels: {labels}")
            return False
        
        # If _owner is empty/None, include all customer-reported issues
        if not self._owner:
            logger.debug(f"Issue #{issue_number}: Included (customer-reported + empty owner filter)")
            return True
        
        # Apply owner-specific filtering logic
        if self._owner == "Service":
            # Service team issues: must have "Service Attention" label
            has_service = "Service Attention" in labels
            logger.debug(f"Issue #{issue_number}: {'Included' if has_service else 'Excluded'} (customer-reported + Service owner - has Service Attention: {has_service})")
            return has_service
            
        elif self._owner == "CXP":
            # CXP team issues: must have "CXP Attention" label  
            has_cxp = "CXP Attention" in labels
            logger.debug(f"Issue #{issue_number}: {'Included' if has_cxp else 'Excluded'} (customer-reported + CXP owner - has CXP Attention: {has_cxp})")
            return has_cxp
            
        elif self._owner == "SDK":
            # SDK team issues: customer-reported but NOT Service or CXP attention
            has_service = "Service Attention" in labels
            has_cxp = "CXP Attention" in labels
            is_sdk = not (has_service or has_cxp)
            logger.debug(f"Issue #{issue_number}: {'Included' if is_sdk else 'Excluded'} (customer-reported + SDK owner - Service: {has_service}, CXP: {has_cxp})")
            return is_sdk
        
        # Default fallback: customer-reported issues
        logger.debug(f"Issue #{issue_number}: Included (customer-reported + default fallback)")
        return True
    
    def _is_customer_reported(self, issue: Dict) -> bool:
        """Legacy method - now redirects to SDK filtering logic."""
        return self._is_sdk_related_issue(issue)
    
    async def _check_issue_sla_compliance(self, issue: Dict) -> List[SLAAlert]:
        """Check a single issue for SLA compliance."""
        alerts = []
        
        try:
            issue_number = issue['number']
            title = issue['title']
            url = issue['html_url']
            created_at = datetime.fromisoformat(issue['created_at'].replace('Z', '+00:00'))
            state = issue['state']
            labels = [label.get('name', '') for label in issue.get('labels', [])]
            assignees = [assignee['login'] for assignee in issue.get('assignees', [])]
            author = issue.get('user', {}).get('login', 'unknown')
            
            # Classify the issue
            issue_data = {
                'title': title,
                'body': '',  # We don't have body in this context
                'labels': labels,  # Pass label strings to classifier
                'created_at': created_at.isoformat(),
                'state': state,
                'user': {'login': author} if author else {'login': 'unknown'}
            }
            issue_type, priority = self.classifier.classify_issue(issue_data)
            
            now = datetime.now(timezone.utc)
            
            # Check FQR (First Quality Response) for all customer issues
            fqr_alert = await self._check_fqr_compliance(
                issue_number, title, url, created_at, state, labels, 
                assignees, author, priority, now
            )
            if fqr_alert:
                alerts.append(fqr_alert)
            
            # Check resolution SLAs based on issue type
            if issue_type == IssueType.QUESTION:
                resolution_alert = await self._check_question_resolution(
                    issue_number, title, url, created_at, state, labels,
                    assignees, author, priority, now
                )
                if resolution_alert:
                    alerts.append(resolution_alert)
            
            elif issue_type == IssueType.BUG:
                resolution_alert = await self._check_bug_resolution(
                    issue_number, title, url, created_at, state, labels,
                    assignees, author, priority, now
                )
                if resolution_alert:
                    alerts.append(resolution_alert)
            
        except Exception as e:
            logger.error(f"Error checking SLA compliance for issue {issue.get('number', 'unknown')}: {str(e)}")
        
        return alerts
    
    async def _check_fqr_compliance(self, issue_number: int, title: str, url: str,
                                  created_at: datetime, state: str, labels: List[str],
                                  assignees: List[str], author: str, priority: str,
                                  now: datetime) -> Optional[SLAAlert]:
        """Check First Quality Response compliance."""
        
        # Skip if issue is closed (FQR only applies to response time)
        if state == 'closed':
            return None
        
        # Check if there's been a quality response
        has_quality_response = await self._has_quality_response(issue_number)
        
        if has_quality_response:
            return None  # FQR already met
        
        # Calculate business days since creation
        business_days_elapsed = self.business_days.count_business_days_between(
            created_at, now
        )
        
        days_until_breach = self.fqr_deadline - business_days_elapsed
        
        # Determine alert type
        if days_until_breach < 0:
            # Already breached
            return SLAAlert(
                issue_number=issue_number,
                title=title,
                url=url,
                alert_type='breach',
                sla_metric='fqr',
                days_overdue=abs(days_until_breach),
                days_until_breach=0,
                assignees=assignees,
                created_at=created_at,
                priority=priority,
                labels=labels,
                author=author
            )
        elif days_until_breach <= self.warning_threshold:
            # Near breach
            return SLAAlert(
                issue_number=issue_number,
                title=title,
                url=url,
                alert_type='near_breach',
                sla_metric='fqr',
                days_overdue=0,
                days_until_breach=days_until_breach,
                assignees=assignees,
                created_at=created_at,
                priority=priority,
                labels=labels,
                author=author
            )
        
        return None
    
    async def _check_question_resolution(self, issue_number: int, title: str, url: str,
                                       created_at: datetime, state: str, labels: List[str],
                                       assignees: List[str], author: str, priority: str,
                                       now: datetime) -> Optional[SLAAlert]:
        """Check 30-day question resolution compliance."""
        
        # Calculate days since creation
        days_elapsed = (now - created_at).days
        days_until_breach = self.question_deadline - days_elapsed
        
        if state == 'open':
            # Open question - check SLA status
            if days_until_breach < 0:
                # Already breached - open question past 30 days
                return SLAAlert(
                    issue_number=issue_number,
                    title=title,
                    url=url,
                    alert_type='breach',
                    sla_metric='question_resolution',
                    days_overdue=abs(days_until_breach),
                    days_until_breach=0,
                    assignees=assignees,
                    created_at=created_at,
                    priority=priority,
                    labels=labels,
                    author=author
                )
            elif days_until_breach <= self.warning_threshold:
                # Near breach - question approaching 30-day deadline (≤2 days remaining)
                return SLAAlert(
                    issue_number=issue_number,
                    title=title,
                    url=url,
                    alert_type='near_breach',
                    sla_metric='question_resolution',
                    days_overdue=0,
                    days_until_breach=days_until_breach,
                    assignees=assignees,
                    created_at=created_at,
                    priority=priority,
                    labels=labels,
                    author=author
                )
            else:
                # "In Play" - all open questions under 30 days (matches KQL logic)
                # This represents questions that are being tracked for 30-day resolution SLA
                return SLAAlert(
                    issue_number=issue_number,
                    title=title,
                    url=url,
                    alert_type='warning',  # "In Play" status - needs tracking but not urgent
                    sla_metric='question_resolution',
                    days_overdue=0,
                    days_until_breach=days_until_breach,
                    assignees=assignees,
                    created_at=created_at,
                    priority=priority,
                    labels=labels,
                    author=author
                )
        
        return None
    
    async def _check_bug_resolution(self, issue_number: int, title: str, url: str,
                                  created_at: datetime, state: str, labels: List[str],
                                  assignees: List[str], author: str, priority: str,
                                  now: datetime) -> Optional[SLAAlert]:
        """Check 90-day bug resolution compliance."""
        
        # Calculate days since creation
        days_elapsed = (now - created_at).days
        days_until_breach = self.bug_deadline - days_elapsed
        
        if state == 'open':
            # Open bug - check SLA status
            if days_until_breach < 0:
                # Already breached - open bug past 90 days
                return SLAAlert(
                    issue_number=issue_number,
                    title=title,
                    url=url,
                    alert_type='breach',
                    sla_metric='bug_resolution',
                    days_overdue=abs(days_until_breach),
                    days_until_breach=0,
                    assignees=assignees,
                    created_at=created_at,
                    priority=priority,
                    labels=labels,
                    author=author
                )
            elif days_until_breach <= self.warning_threshold:
                # Near breach - bug approaching 90-day deadline (≤2 days remaining)
                return SLAAlert(
                    issue_number=issue_number,
                    title=title,
                    url=url,
                    alert_type='near_breach',
                    sla_metric='bug_resolution',
                    days_overdue=0,
                    days_until_breach=days_until_breach,
                    assignees=assignees,
                    created_at=created_at,
                    priority=priority,
                    labels=labels,
                    author=author
                )
            else:
                # "In Play" - all open bugs under 90 days (matches KQL logic)
                # This represents bugs that are being tracked for 90-day resolution SLA
                return SLAAlert(
                    issue_number=issue_number,
                    title=title,
                    url=url,
                    alert_type='warning',  # "In Play" status - needs tracking but not urgent
                    sla_metric='bug_resolution',
                    days_overdue=0,
                    days_until_breach=days_until_breach,
                    assignees=assignees,
                    created_at=created_at,
                    priority=priority,
                    labels=labels,
                    author=author
                )
        
        return None
    
    async def _has_quality_response(self, issue_number: int) -> bool:
        """Check if issue has received a quality (non-bot) response."""
        try:
            if MCP_AVAILABLE:
                # Get issue comments using MCP
                comments = await self.github_client.get_issue_comments(
                    self.settings.GITHUB_REPOSITORY.split('/')[0],
                    self.settings.GITHUB_REPOSITORY.split('/')[1],
                    issue_number
                )
            else:
                # Fallback method
                comments = await self.github_client.get_issue_comments(issue_number)
            
            # Check for non-bot responses from team members
            for comment in comments:
                author = comment.get('user', {}).get('login', '')
                author_type = comment.get('user', {}).get('type', '')
                
                # Skip bot responses
                if author_type == 'Bot' or author.endswith('[bot]'):
                    continue
                
                # Check if author is a team member (has write access or is assignee)
                if await self._is_team_member(author):
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking quality response for issue {issue_number}: {str(e)}")
            return False
    
    async def _is_team_member(self, username: str) -> bool:
        """Check if user is a team member."""
        try:
            # Check if user has write access to the repository
            response = await self.github_client._make_request(
                f"https://api.github.com/repos/{self.settings.GITHUB_REPOSITORY}/collaborators/{username}/permission"
            )
            
            if response:
                permission = response.get('permission', '')
                # Users with write, maintain, or admin access are team members
                return permission in ['write', 'maintain', 'admin']
                
        except Exception as e:
            logger.debug(f"Could not check permission for {username}: {str(e)}")
        
        # Fallback: Check against known team member list from alias mapper
        try:
            member_info = self.alias_mapper.get_member_info(username)
            if member_info and member_info.email:
                # If we have alias mapping, they're likely a team member
                return True
        except Exception:
            pass
        
        # Additional fallback for known Microsoft team members
        known_team_members = [
            'g2vinay', 'vcolin7', 'trande4884', 'dibahlfi', 'xinlian12', 
            'kushagraThapar', 'FabianMeiswinkel', 'srnagar', 'XiaofeiCao',
            'v-hongli1', 'browndav-msft', 'rajkumar-rangaraj', 'moarychan',
            'ibrandes', 'joshfree', 'anannya03', 'mrm9084', 'yanivnahoum',
            'Netyyyy', 'rujche', 'piyushjo15', 'karishma-chawla'
        ]
        
        return username.lower() in [name.lower() for name in known_team_members]
    
    async def _send_daily_alert_report(self, alerts: List[SLAAlert]) -> None:
        """Generate daily SLA alert report as EML file."""
        try:
            logger.info(f"Generating daily SLA alert report with {len(alerts)} alerts")
            
            # Generate EML file for manual forwarding
            eml_generator = EMLReportGenerator(self.settings)
            report_content = self._generate_alert_report_content(alerts)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"daily_sla_alert_{timestamp}.eml"
            
            eml_path = await eml_generator.generate_daily_alert_report(alerts, filename, report_content)
            eml_generated = eml_path is not None
            
            await self.eml_generator.generate_daily_alert_report(
                alerts, filename, report_content
            )
            
            if eml_generated:
                logger.info(f"� EML reports generated successfully: {filename}")
                logger.info(f"📧 Open the EML files in Outlook to forward manually")
            else:
                logger.warning(f"📁 Backup EML report saved: {filename}")
            
        except Exception as e:
            logger.error(f"Error generating daily alert report: {str(e)}")
    
    def _generate_alert_report_content(self, alerts: List[SLAAlert]) -> Dict:
        """Generate content for the alert report."""
        
        # Categorize alerts
        breaches = [a for a in alerts if a.alert_type == 'breach']
        near_breaches = [a for a in alerts if a.alert_type == 'near_breach']
        
        # Group by SLA metric
        fqr_alerts = [a for a in alerts if a.sla_metric == 'fqr']
        question_alerts = [a for a in alerts if a.sla_metric == 'question_resolution']
        bug_alerts = [a for a in alerts if a.sla_metric == 'bug_resolution']
        
        return {
            'total_alerts': len(alerts),
            'breaches': len(breaches),
            'near_breaches': len(near_breaches),
            'fqr_alerts': len(fqr_alerts),
            'question_alerts': len(question_alerts),
            'bug_alerts': len(bug_alerts),
            'alerts': alerts,
            'summary': {
                'critical_issues': [a for a in alerts if a.alert_type == 'breach'],
                'warning_issues': [a for a in alerts if a.alert_type == 'near_breach'],
                'most_overdue': max(alerts, key=lambda x: x.days_overdue) if alerts else None,
                'urgent_actions_needed': len([a for a in alerts if a.days_until_breach <= 1])
            }
        }
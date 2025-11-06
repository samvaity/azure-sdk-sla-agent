"""
SLA calculation engine for computing and tracking SLA metrics.

This module handles the core SLA calculations including First Quality Response,
30-day question resolution, and 90-day bug resolution metrics.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from .business_days import BusinessDaysCalculator
from .issue_classifier import IssueClassifier, IssueType, IssuePriority
from ..config.settings import Settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SLAMetrics:
    """Container for SLA metric calculations."""
    fqr_total: int = 0
    fqr_met: int = 0
    fqr_percentage: float = 0.0
    
    questions_total: int = 0
    questions_met: int = 0
    questions_percentage: float = 0.0
    
    bugs_total: int = 0
    bugs_met: int = 0
    bugs_percentage: float = 0.0
    
    def to_dict(self) -> Dict:
        """Convert metrics to dictionary format."""
        return {
            "fqr": {
                "total": self.fqr_total,
                "met": self.fqr_met,
                "percentage": self.fqr_percentage
            },
            "questions": {
                "total": self.questions_total,
                "met": self.questions_met,
                "percentage": self.questions_percentage
            },
            "bugs": {
                "total": self.bugs_total,
                "met": self.bugs_met,
                "percentage": self.bugs_percentage
            }
        }


@dataclass
class IssueDeadline:
    """Container for issue deadline information."""
    issue_number: int
    issue_title: str
    issue_type: IssueType
    priority: IssuePriority
    created_at: datetime
    deadline: datetime
    days_remaining: int
    is_overdue: bool
    assignees: List[str]
    url: str


class SLACalculator:
    """Calculates SLA metrics and deadlines for GitHub issues."""
    
    def __init__(self, settings: Settings):
        """Initialize the SLA calculator with settings."""
        self.settings = settings
        self.business_days = BusinessDaysCalculator(settings)
        self.classifier = IssueClassifier()
        
        # SLA deadline configurations
        self.fqr_deadline_days = settings.FQR_DEADLINE_DAYS
        self.question_deadline_days = settings.QUESTION_DEADLINE_DAYS
        self.bug_deadline_days = settings.BUG_DEADLINE_DAYS
    
    def calculate_monthly_sla_metrics(self, issues: List[Dict], 
                                    target_month: int, target_year: int) -> SLAMetrics:
        """
        Calculate SLA metrics for a specific month.
        
        Args:
            issues: List of issue dictionaries
            target_month: Target month (1-12)
            target_year: Target year
            
        Returns:
            SLAMetrics object with calculated percentages
        """
        logger.info(f"Calculating SLA metrics for {target_year}-{target_month:02d}")
        
        metrics = SLAMetrics()
        
        for issue in issues:
            # Filter issues that meet SLA deadline in the target month
            if not self._issue_meets_deadline_in_month(issue, target_month, target_year):
                continue
            
            issue_type, priority = self.classifier.classify_issue(issue)
            
            # First Quality Response (FQR) SLA
            if self._should_apply_fqr_sla(issue):
                metrics.fqr_total += 1
                if self._is_fqr_met(issue):
                    metrics.fqr_met += 1
            
            # 30-day Question Resolution SLA
            if issue_type == IssueType.QUESTION and issue.get("state") == "closed":
                metrics.questions_total += 1
                if self._is_question_sla_met(issue):
                    metrics.questions_met += 1
            
            # 90-day Bug Resolution SLA
            if issue_type == IssueType.BUG and issue.get("state") == "closed":
                metrics.bugs_total += 1
                if self._is_bug_sla_met(issue):
                    metrics.bugs_met += 1
        
        # Calculate percentages
        if metrics.fqr_total > 0:
            metrics.fqr_percentage = (metrics.fqr_met / metrics.fqr_total) * 100
        
        if metrics.questions_total > 0:
            metrics.questions_percentage = (metrics.questions_met / metrics.questions_total) * 100
        
        if metrics.bugs_total > 0:
            metrics.bugs_percentage = (metrics.bugs_met / metrics.bugs_total) * 100
        
        logger.info(f"SLA Metrics - FQR: {metrics.fqr_percentage:.1f}% "
                   f"Questions: {metrics.questions_percentage:.1f}% "
                   f"Bugs: {metrics.bugs_percentage:.1f}%")
        
        return metrics
    
    def get_upcoming_deadlines(self, issues: List[Dict], days_ahead: int = 7) -> List[IssueDeadline]:
        """
        Get issues with upcoming deadlines within the specified number of days.
        
        Args:
            issues: List of issue dictionaries
            days_ahead: Number of days to look ahead for deadlines
            
        Returns:
            List of IssueDeadline objects sorted by deadline
        """
        upcoming_deadlines = []
        now = datetime.now(timezone.utc)
        
        for issue in issues:
            # Skip closed issues
            if issue.get("state") == "closed":
                continue
            
            deadline = self._calculate_issue_deadline(issue)
            if not deadline:
                continue
            
            days_remaining = (deadline - now).days
            
            # Include issues with upcoming deadlines or overdue issues
            if days_remaining <= days_ahead:
                issue_type, priority = self.classifier.classify_issue(issue)
                
                deadline_info = IssueDeadline(
                    issue_number=issue["number"],
                    issue_title=issue["title"],
                    issue_type=issue_type,
                    priority=priority,
                    created_at=issue["created_at"],
                    deadline=deadline,
                    days_remaining=days_remaining,
                    is_overdue=days_remaining < 0,
                    assignees=issue.get("assignees", []),
                    url=issue["url"]
                )
                
                upcoming_deadlines.append(deadline_info)
        
        # Sort by deadline (overdue first, then by deadline date)
        upcoming_deadlines.sort(key=lambda x: (not x.is_overdue, x.deadline))
        
        logger.info(f"Found {len(upcoming_deadlines)} issues with upcoming deadlines")
        return upcoming_deadlines
    
    def get_overdue_issues(self, issues: List[Dict]) -> List[IssueDeadline]:
        """Get all overdue issues."""
        overdue_issues = []
        now = datetime.now(timezone.utc)
        
        for issue in issues:
            if issue.get("state") == "closed":
                continue
                
            deadline = self._calculate_issue_deadline(issue)
            if not deadline:
                continue
            
            if deadline < now:
                issue_type, priority = self.classifier.classify_issue(issue)
                
                deadline_info = IssueDeadline(
                    issue_number=issue["number"],
                    issue_title=issue["title"],
                    issue_type=issue_type,
                    priority=priority,
                    created_at=issue["created_at"],
                    deadline=deadline,
                    days_remaining=(deadline - now).days,
                    is_overdue=True,
                    assignees=issue.get("assignees", []),
                    url=issue["url"]
                )
                
                overdue_issues.append(deadline_info)
        
        # Sort by how overdue they are (most overdue first)
        overdue_issues.sort(key=lambda x: x.deadline)
        
        logger.info(f"Found {len(overdue_issues)} overdue issues")
        return overdue_issues
    
    def _calculate_issue_deadline(self, issue: Dict) -> Optional[datetime]:
        """Calculate the SLA deadline for an issue."""
        created_at = issue.get("created_at")
        if not created_at:
            return None
        
        issue_type, priority = self.classifier.classify_issue(issue)
        
        # Determine which SLA applies
        if self._should_apply_fqr_sla(issue) and not issue.get("first_response_at"):
            # FQR deadline (business days)
            return self.business_days.add_business_days(created_at, self.fqr_deadline_days)
        
        elif issue_type == IssueType.QUESTION:
            # 30-day question resolution (calendar days)
            from datetime import timedelta
            return created_at + timedelta(days=self.question_deadline_days)
        
        elif issue_type == IssueType.BUG:
            # 90-day bug resolution (calendar days)
            from datetime import timedelta
            return created_at + timedelta(days=self.bug_deadline_days)
        
        return None
    
    def _should_apply_fqr_sla(self, issue: Dict) -> bool:
        """Check if FQR SLA should apply to an issue."""
        return self.classifier.should_apply_fqr_sla(issue)
    
    def _is_fqr_met(self, issue: Dict) -> bool:
        """Check if First Quality Response SLA is met."""
        first_response_at = issue.get("first_response_at")
        if not first_response_at:
            return False
        
        created_at = issue.get("created_at")
        if not created_at:
            return False
        
        # Calculate business days between creation and first response
        business_days_to_response = self.business_days.count_business_days_between(
            created_at, first_response_at
        )
        
        return business_days_to_response <= self.fqr_deadline_days
    
    def _is_question_sla_met(self, issue: Dict) -> bool:
        """Check if 30-day question resolution SLA is met."""
        created_at = issue.get("created_at")
        closed_at = issue.get("closed_at")
        
        if not created_at or not closed_at:
            return False
        
        # Calculate calendar days between creation and closure
        resolution_days = (closed_at - created_at).days
        
        return resolution_days <= self.question_deadline_days
    
    def _is_bug_sla_met(self, issue: Dict) -> bool:
        """Check if 90-day bug resolution SLA is met."""
        created_at = issue.get("created_at")
        closed_at = issue.get("closed_at")
        
        if not created_at or not closed_at:
            return False
        
        # Calculate calendar days between creation and closure
        resolution_days = (closed_at - created_at).days
        
        return resolution_days <= self.bug_deadline_days
    
    def _issue_meets_deadline_in_month(self, issue: Dict, month: int, year: int) -> bool:
        """
        Check if an issue meets its SLA deadline within the specified month.
        
        This is used for monthly SLA reporting - issues are counted in the month
        their deadline falls in.
        """
        deadline = self._calculate_issue_deadline(issue)
        if not deadline:
            return False
        
        deadline_month = deadline.month
        deadline_year = deadline.year
        
        return deadline_month == month and deadline_year == year
    
    def get_sla_performance_trend(self, issues: List[Dict], months: int = 6) -> Dict:
        """
        Get SLA performance trend over the specified number of months.
        
        Args:
            issues: List of issue dictionaries
            months: Number of months to include in trend
            
        Returns:
            Dictionary with monthly SLA metrics
        """
        from datetime import datetime, timedelta
        from dateutil.relativedelta import relativedelta
        
        now = datetime.now()
        trend_data = {}
        
        for i in range(months):
            target_date = now - relativedelta(months=i)
            target_month = target_date.month
            target_year = target_date.year
            
            month_key = f"{target_year}-{target_month:02d}"
            metrics = self.calculate_monthly_sla_metrics(issues, target_month, target_year)
            trend_data[month_key] = metrics.to_dict()
        
        return trend_data
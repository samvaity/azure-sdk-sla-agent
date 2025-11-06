"""
Email notification system for SLA monitoring alerts (SMTP DISABLED).

This module provides notification interfaces but does not send emails.
All email functionality has been moved to EML file generation.
"""

from typing import List, Dict
from datetime import datetime

from ..config.settings import Settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


class EmailNotifier:
    """Handles email notifications for the SLA monitoring system."""
    
    def __init__(self, settings: Settings):
        """Initialize email notifier with settings (SMTP disabled)."""
        self.settings = settings
        # SMTP settings removed - email sending disabled
        logger.info("📧 Email notifier initialized (SMTP sending disabled)")
        
    async def send_new_issues_notification(self, recipients: List[str], 
                                         issues: List[Dict], subject: str) -> bool:
        """Send notification for new customer-reported issues."""
        try:
            body = self._generate_new_issues_email_body(issues)
            return await self._send_email(recipients, subject, body)
        except Exception as e:
            logger.error(f"Error sending new issues notification: {e}")
            return False
    
    async def send_deadline_notification(self, recipients: List[str],
                                       deadlines: List, subject: str) -> bool:
        """Send notification for approaching SLA deadlines."""
        try:
            body = self._generate_deadline_email_body(deadlines)
            return await self._send_email(recipients, subject, body)
        except Exception as e:
            logger.error(f"Error sending deadline notification: {e}")
            return False
    
    async def send_overdue_notification(self, recipients: List[str],
                                      overdue_issues: List, subject: str) -> bool:
        """Send notification for overdue SLA issues.""" 
        try:
            body = self._generate_overdue_email_body(overdue_issues)
            return await self._send_email(recipients, subject, body)
        except Exception as e:
            logger.error(f"Error sending overdue notification: {e}")
            return False
    
    async def send_monthly_report(self, recipients: List[str], 
                                report_data: Dict, subject: str) -> bool:
        """Send monthly SLA performance report."""
        try:
            body = self._generate_monthly_report_body(report_data)
            return await self._send_email(recipients, subject, body)
        except Exception as e:
            logger.error(f"Error sending monthly report: {e}")
            return False
    
    async def _send_email(self, recipients: List[str], subject: str, 
                         body: str, is_html: bool = True) -> bool:
        """Send an email with the specified content (SMTP sending disabled)."""
        logger.warning("📧 SMTP email sending has been disabled")
        logger.info(f"   Would send to: {recipients}")
        logger.info(f"   Subject: {subject}")
        logger.info("   💡 Use EML file generation instead for manual forwarding")
        return False  # Always return False since SMTP is disabled
    
    def _generate_new_issues_email_body(self, issues: List[Dict]) -> str:
        """Generate HTML email body for new issues notification."""
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #0078d4; color: white; padding: 15px; margin-bottom: 20px; }}
                .issue {{ border: 1px solid #ddd; margin: 10px 0; padding: 15px; background-color: #f9f9f9; }}
                .issue-title {{ font-weight: bold; color: #0078d4; margin-bottom: 5px; }}
                .issue-meta {{ font-size: 0.9em; color: #666; margin-bottom: 10px; }}
                .issue-body {{ margin-top: 10px; }}
                .urgent {{ border-left: 4px solid #ff6b6b; }}
                .warning {{ border-left: 4px solid #ffd93d; }}
                .info {{ border-left: 4px solid #6bcf7f; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>🔔 New Customer Issues - SLA Tracking Required</h2>
                <p>The following {len(issues)} customer-reported issues require attention within 3 business days:</p>
            </div>
        """
        
        for issue in issues:
            created_date = issue.get("created_at", datetime.now())
            if isinstance(created_date, str):
                created_date = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
            
            assignees_text = ", ".join(issue.get("assignees", [])) or "Unassigned"
            labels_text = ", ".join(issue.get("labels", [])) or "No labels"
            
            issue_body = issue.get("body", "")[:300]  # Truncate long bodies
            if len(issue.get("body", "")) > 300:
                issue_body += "..."
            
            # Fix f-string issue by doing replacement outside
            issue_body_html = issue_body.replace('\n', '<br>')
            
            html += f"""
            <div class="issue warning">
                <div class="issue-title">
                    <a href="{issue.get('url', '#')}">#{issue['number']}: {issue['title']}</a>
                </div>
                <div class="issue-meta">
                    <strong>Created:</strong> {created_date.strftime('%Y-%m-%d %H:%M UTC')} | 
                    <strong>Author:</strong> {issue.get('author', 'Unknown')} | 
                    <strong>Assignees:</strong> {assignees_text} |
                    <strong>Labels:</strong> {labels_text}
                </div>
                <div class="issue-body">
                    {issue_body_html}
                </div>
            </div>
            """
        
        html += """
            <hr style="margin: 30px 0;">
            <p><strong>Action Required:</strong></p>
            <ul>
                <li>Provide a quality initial response within 3 business days</li>
                <li>Assign appropriate team members if not already assigned</li>
                <li>Add appropriate labels for issue classification</li>
                <li>Escalate to management if critical or blocking issues</li>
            </ul>
            
            <p><em>This is an automated notification from the SLA Monitoring Agent. 
            Reply to this email will not be monitored.</em></p>
        </body>
        </html>
        """
        
        return html
    
    def _generate_deadline_email_body(self, deadlines: List) -> str:
        """Generate HTML email body for deadline notification."""
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #ff6b6b; color: white; padding: 15px; margin-bottom: 20px; }}
                .deadline {{ border: 1px solid #ddd; margin: 10px 0; padding: 15px; }}
                .overdue {{ background-color: #ffebee; border-left: 4px solid #f44336; }}
                .urgent {{ background-color: #fff3e0; border-left: 4px solid #ff9800; }}
                .approaching {{ background-color: #f3e5f5; border-left: 4px solid #9c27b0; }}
                .deadline-title {{ font-weight: bold; margin-bottom: 5px; }}
                .deadline-meta {{ font-size: 0.9em; color: #666; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>⚠️ SLA Deadlines Approaching - Immediate Action Required</h2>
                <p>{len(deadlines)} issues have approaching SLA deadlines:</p>
            </div>
        """
        
        for deadline in deadlines:
            css_class = "overdue" if deadline.is_overdue else "urgent" if deadline.days_remaining <= 1 else "approaching"
            
            status_text = "OVERDUE" if deadline.is_overdue else f"{deadline.days_remaining} days remaining"
            assignees_text = ", ".join(deadline.assignees) or "Unassigned"
            
            html += f"""
            <div class="deadline {css_class}">
                <div class="deadline-title">
                    <a href="{deadline.url}">#{deadline.issue_number}: {deadline.issue_title}</a>
                </div>
                <div class="deadline-meta">
                    <strong>Type:</strong> {deadline.issue_type.value.title()} | 
                    <strong>Priority:</strong> {deadline.priority.value.title()} | 
                    <strong>Status:</strong> {status_text} |
                    <strong>Assignees:</strong> {assignees_text}
                </div>
            </div>
            """
        
        html += """
            </div>
            
            <hr style="margin: 30px 0;">
            <p><strong>Immediate Actions Required:</strong></p>
            <ul>
                <li>Review and respond to overdue issues immediately</li>
                <li>Provide quality responses for approaching FQR deadlines</li>
                <li>Close resolved questions and bugs</li>
                <li>Escalate blocked or complex issues</li>
            </ul>
            
            <p><em>This is an automated notification from the SLA Monitoring Agent.</em></p>
        </body>
        </html>
        """
        
        return html
    
    def _generate_overdue_email_body(self, overdue_issues: List) -> str:
        """Generate HTML email body for overdue issues notification."""
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #d32f2f; color: white; padding: 15px; margin-bottom: 20px; }}
                .overdue {{ border: 1px solid #f44336; margin: 10px 0; padding: 15px; background-color: #ffebee; }}
                .overdue-title {{ font-weight: bold; color: #d32f2f; margin-bottom: 5px; }}
                .overdue-meta {{ font-size: 0.9em; color: #666; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>🚨 URGENT: SLA Deadlines Missed - Escalation Required</h2>
                <p>{len(overdue_issues)} issues have missed their SLA deadlines and require immediate escalation:</p>
            </div>
        """
        
        for issue in overdue_issues:
            days_overdue = abs(issue.days_remaining)
            assignees_text = ", ".join(issue.assignees) or "Unassigned"
            
            html += f"""
            <div class="overdue">
                <div class="overdue-title">
                    <a href="{issue.url}">#{issue.issue_number}: {issue.issue_title}</a>
                </div>
                <div class="overdue-meta">
                    <strong>Type:</strong> {issue.issue_type.value.title()} | 
                    <strong>Priority:</strong> {issue.priority.value.title()} | 
                    <strong>Overdue by:</strong> {days_overdue} days |
                    <strong>Assignees:</strong> {assignees_text}
                </div>
            </div>
            """
        
        html += """
            <hr style="margin: 30px 0;">
            <p><strong>ESCALATION REQUIRED:</strong></p>
            <ul>
                <li>Review all overdue issues with team leads immediately</li>
                <li>Determine root cause for SLA misses</li>
                <li>Implement corrective actions</li>
                <li>Update customers on resolution timeline</li>
                <li>Consider process improvements to prevent future occurrences</li>
            </ul>
            
            <p><em>This is an automated escalation from the SLA Monitoring Agent.</em></p>
        </body>
        </html>
        """
        
        return html
    
    def _generate_monthly_report_body(self, report_data: Dict) -> str:
        """Generate HTML email body for monthly SLA report."""
        metrics = report_data.get("metrics", {})
        month_year = report_data.get("month_year", "Unknown")
        
        fqr = metrics.get("fqr", {})
        questions = metrics.get("questions", {})
        bugs = metrics.get("bugs", {})
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #0078d4; color: white; padding: 15px; margin-bottom: 20px; }}
                .metric {{ border: 1px solid #ddd; margin: 10px; padding: 15px; display: inline-block; width: 200px; text-align: center; }}
                .good {{ background-color: #d4edda; border-color: #c3e6cb; }}
                .warning {{ background-color: #fff3cd; border-color: #ffeaa7; }}
                .poor {{ background-color: #f8d7da; border-color: #f5c6cb; }}
                .percentage {{ font-size: 2em; font-weight: bold; }}
                .metric-title {{ font-weight: bold; margin-bottom: 10px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>📊 Monthly SLA Performance Report - {month_year}</h2>
                <p>Summary of SLA compliance metrics for the reporting period</p>
            </div>
            
            <div style="text-align: center; margin: 30px 0;">
        """
        
        # FQR Metric
        fqr_percentage = fqr.get("percentage", 0)
        fqr_class = "good" if fqr_percentage >= 85 else "warning" if fqr_percentage >= 70 else "poor"
        
        html += f"""
                <div class="metric {fqr_class}">
                    <div class="metric-title">First Quality Response</div>
                    <div class="percentage">{fqr_percentage:.1f}%</div>
                    <div>{fqr.get('met', 0)} of {fqr.get('total', 0)} issues</div>
                    <div><small>Target: 3 business days</small></div>
                </div>
        """
        
        # Questions Metric
        questions_percentage = questions.get("percentage", 0)
        questions_class = "good" if questions_percentage >= 85 else "warning" if questions_percentage >= 70 else "poor"
        
        html += f"""
                <div class="metric {questions_class}">
                    <div class="metric-title">Question Resolution</div>
                    <div class="percentage">{questions_percentage:.1f}%</div>
                    <div>{questions.get('met', 0)} of {questions.get('total', 0)} questions</div>
                    <div><small>Target: 30 days</small></div>
                </div>
        """
        
        # Bugs Metric
        bugs_percentage = bugs.get("percentage", 0)
        bugs_class = "good" if bugs_percentage >= 85 else "warning" if bugs_percentage >= 70 else "poor"
        
        html += f"""
                <div class="metric {bugs_class}">
                    <div class="metric-title">Bug Resolution</div>
                    <div class="percentage">{bugs_percentage:.1f}%</div>
                    <div>{bugs.get('met', 0)} of {bugs.get('total', 0)} bugs</div>
                    <div><small>Target: 90 days</small></div>
                </div>
            </div>
        """
        
        # Additional insights
        html += """
            <hr style="margin: 30px 0;">
            <h3>Key Insights:</h3>
            <ul>
        """
        
        if fqr_percentage < 85:
            html += f"<li>⚠️ FQR performance below target - consider team capacity or response process improvements</li>"
        
        if questions_percentage < 85:
            html += f"<li>⚠️ Question resolution time needs improvement - review support processes</li>"
        
        if bugs_percentage < 85:
            html += f"<li>⚠️ Bug resolution time exceeding target - consider development process optimization</li>"
        
        if all(m.get("percentage", 0) >= 85 for m in [fqr, questions, bugs]):
            html += "<li>✅ All SLA metrics meeting targets - excellent performance!</li>"
        
        html += """
            </ul>
            
            <p><em>Generated by SLA Monitoring Agent on {}</em></p>
        </body>
        </html>
        """.format(datetime.now().strftime('%Y-%m-%d %H:%M UTC'))
        
        return html
    
    async def test_connection(self) -> bool:
        """Test email server connection (SMTP disabled)."""
        logger.info("📧 SMTP connection testing disabled - using EML generation instead")
        return False  # Always return False since SMTP is disabled
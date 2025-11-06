"""
EML Report Generator for SLA Agent

This module generates comprehensive SLA reports in EML (email) format that can be:
- Saved as .eml files for email clients
- Imported into Outlook, Thunderbird, etc.
- Sent via email systems
- Archived for compliance
"""

import email
import email.utils
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from typing import List, Dict
from pathlib import Path

from ..config.settings import Settings
from ..utils.logger import get_logger
from ..utils.alias_mapper import AliasMapper

logger = get_logger(__name__)


class EMLReportGenerator:
    """Generate comprehensive SLA reports in EML format."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.alias_mapper = AliasMapper()
        
    
    async def generate_daily_alert_report(self, alerts: List, filename: str, report_content: Dict) -> str:
        """Generate daily SLA alert report in EML format."""
        logger.info(f"Generating daily SLA alert report with {len(alerts)} alerts...")
        
        try:
            # Create multipart message
            msg = MIMEMultipart('alternative')
            
            # Email headers
            msg['Subject'] = f'🚨 Daily SLA Alert Report - {datetime.now().strftime("%Y-%m-%d")}'
            msg['From'] = self.settings.EMAIL_FROM
            msg['To'] = self.settings.EMAIL_TO
            msg['Date'] = email.utils.formatdate(localtime=True)
            msg['X-Priority'] = '1'  # High priority for alert emails
            msg['X-MSMail-Priority'] = 'High'  # Outlook compatibility
            msg['X-Mailer'] = 'Azure SDK SLA Agent v1.0'
            msg['Message-ID'] = email.utils.make_msgid(domain='azure.microsoft.com')
            
            # Generate content
            text_content = self._generate_alert_text_content(alerts, report_content)
            html_content = self._generate_alert_html_content(alerts, report_content)
            
            # Create text and HTML parts
            text_part = MIMEText(text_content, 'plain', 'utf-8')
            html_part = MIMEText(html_content, 'html', 'utf-8')
            
            # Attach parts
            msg.attach(text_part)
            msg.attach(html_part)
            
            # Save to file
            output_path = Path(self.settings.OUTPUT_DIR) / filename
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(msg.as_string())
            
            logger.info(f"Daily SLA alert report saved to: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"Error generating daily alert report: {str(e)}")
            raise


    


    

    
    def _generate_alert_text_content(self, alerts: List, report_content: Dict) -> str:
        """Generate plain text content for daily SLA alert report."""
        
        total_alerts = report_content['total_alerts']
        breaches = report_content['breaches']
        near_breaches = report_content['near_breaches']
        
        text = f"""
🚨 DAILY SLA ALERT REPORT - {datetime.now().strftime('%Y-%m-%d')}
================================================================

EXECUTIVE SUMMARY
=================
Total SLA Alerts: {total_alerts}
- Critical Breaches: {breaches}
- Near Breaches (within 2 days): {near_breaches}

SLA METRICS AFFECTED
====================
- First Quality Response (FQR): {report_content['fqr_alerts']} alerts
- 30-Day Question Resolution: {report_content['question_alerts']} alerts  
- 90-Day Bug Resolution: {report_content['bug_alerts']} alerts

CRITICAL ISSUES REQUIRING IMMEDIATE ACTION
==========================================
"""
        
        # Add breach details
        critical_issues = report_content['summary']['critical_issues']
        if critical_issues:
            for alert in critical_issues[:10]:  # Top 10 most critical
                assignee_list = self._format_assignees(alert.assignees)
                text += f"""
Issue #{alert.issue_number}: {alert.title}
  URL: {alert.url}
  SLA Metric: {alert.sla_metric.upper().replace('_', ' ')}
  Days Overdue: {alert.days_overdue}
  Assignees: {assignee_list}
  Priority: {alert.priority}
  Created: {alert.created_at.strftime('%Y-%m-%d')}
"""
        else:
            text += "\n✅ No critical SLA breaches found!\n"
        
        # Add warning issues
        text += f"""

WARNING ISSUES (APPROACHING SLA BREACH)
=======================================
"""
        
        warning_issues = report_content['summary']['warning_issues']
        if warning_issues:
            for alert in warning_issues[:10]:  # Top 10 warnings
                assignee_list = self._format_assignees(alert.assignees)
                text += f"""
Issue #{alert.issue_number}: {alert.title}
  URL: {alert.url}
  SLA Metric: {alert.sla_metric.upper().replace('_', ' ')}
  Days Until Breach: {alert.days_until_breach}
  Assignees: {assignee_list}
  Priority: {alert.priority}
  Created: {alert.created_at.strftime('%Y-%m-%d')}
"""
        else:
            text += "\n✅ No issues approaching SLA breach!\n"
        
        # Add SLA definitions
        text += f"""

SLA DEFINITIONS
===============
🎯 First Quality Response (FQR): 3 business days for initial team response
📋 30-Day Question Resolution: Questions must be closed within 30 calendar days
🐛 90-Day Bug Resolution: Bugs must be closed within 90 calendar days

NEXT STEPS
==========
1. Review critical breaches immediately
2. Assign or reassign unassigned issues
3. Provide quality responses for FQR violations
4. Update issue status and close resolved items

Report generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}
Azure SDK SLA Agent - Automated Monitoring System
"""
        
        return text
    
    def _get_display_metric_name(self, sla_metric: str) -> str:
        """Convert SLA metric to display name."""
        if sla_metric == 'fqr':
            return 'FQR'
        elif sla_metric == 'question_resolution':
            return 'Question'
        elif sla_metric == 'bug_resolution':
            return 'Bug'
        else:
            # Fallback for any unknown metric types
            return sla_metric.replace('_', ' ').title()

    def _format_assignees(self, assignees: List[str]) -> str:
        """Convert GitHub usernames to @Name mailto:email format."""
        if not assignees:
            return "Unassigned"
        
        formatted_assignees = []
        for assignee in assignees:
            # Try to get email from alias mapper
            member = self.alias_mapper.get_member_info(assignee)
            if member:
                formatted_assignees.append(f"@{member.full_name} mailto:{member.email}")
            else:
                # Fallback to GitHub username
                formatted_assignees.append(f"@{assignee}")
        
        return ', '.join(formatted_assignees)

    def _format_assignees_html(self, assignees: List[str]) -> str:
        """Convert GitHub usernames to HTML mailto links for HTML reports."""
        if not assignees:
            return "Unassigned"
        
        formatted_assignees = []
        for assignee in assignees:
            # Try to get email from alias mapper
            member = self.alias_mapper.get_member_info(assignee)
            if member:
                formatted_assignees.append(f'<a href="mailto:{member.email}">@{member.full_name}</a>')
            else:
                # Fallback to GitHub username
                formatted_assignees.append(f"@{assignee}")
        
        return ', '.join(formatted_assignees)

    def _generate_alert_html_content(self, alerts: List, report_content: Dict) -> str:
        """Generate HTML content for daily SLA alert report."""
        
        total_alerts = report_content['total_alerts']
        breaches = report_content['breaches']
        near_breaches = report_content['near_breaches']
        
        # Determine overall status color
        status_color = "#dc3545" if breaches > 0 else "#fd7e14" if near_breaches > 0 else "#28a745"
        status_text = "CRITICAL" if breaches > 0 else "WARNING" if near_breaches > 0 else "GOOD"
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 20px; background-color: #f8f9fa; }}
        .container {{ max-width: 1200px; margin: 0 auto; background-color: white; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, {status_color}, {status_color}CC); color: white; padding: 30px; text-align: center; border-radius: 8px 8px 0 0; }}
        .header h1 {{ margin: 0; font-size: 28px; font-weight: 600; }}
        .header .status {{ font-size: 18px; margin-top: 10px; opacity: 0.9; }}
        .summary {{ padding: 30px; background-color: #f8f9fa; border-bottom: 1px solid #dee2e6; }}
        .metrics {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin: 20px 0; }}
        .metric {{ background: white; padding: 20px; border-radius: 8px; text-align: center; border-left: 4px solid #0078D4; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .metric-value {{ font-size: 32px; font-weight: bold; color: #0078D4; margin-bottom: 5px; }}
        .metric-label {{ color: #6c757d; font-size: 14px; text-transform: uppercase; letter-spacing: 0.5px; }}
        .critical {{ border-left-color: #dc3545; }}
        .critical .metric-value {{ color: #dc3545; }}
        .warning {{ border-left-color: #fd7e14; }}
        .warning .metric-value {{ color: #fd7e14; }}
        .section {{ padding: 30px; }}
        .section h2 {{ color: #2c3e50; border-bottom: 2px solid #0078D4; padding-bottom: 10px; margin-bottom: 20px; }}
        .issue-card {{ background: white; border: 1px solid #dee2e6; border-radius: 8px; margin: 15px 0; padding: 20px; transition: all 0.2s; }}
        .issue-card:hover {{ box-shadow: 0 4px 12px rgba(0,0,0,0.1); }}
        .issue-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }}
        .issue-number {{ font-weight: bold; color: #0078D4; text-decoration: none; }}
        .issue-title {{ font-size: 16px; font-weight: 600; color: #2c3e50; margin: 5px 0; }}
        .issue-meta {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-top: 15px; }}
        .meta-item {{ display: flex; align-items: center; }}
        .meta-label {{ font-weight: 600; color: #6c757d; margin-right: 8px; }}
        .badge {{ padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: 600; text-transform: uppercase; }}
        .badge-critical {{ background-color: #dc3545; color: white; }}
        .badge-warning {{ background-color: #fd7e14; color: white; }}
        .badge-high {{ background-color: #dc3545; color: white; }}
        .badge-medium {{ background-color: #fd7e14; color: white; }}
        .badge-low {{ background-color: #28a745; color: white; }}
        .sla-metric {{ padding: 6px 12px; border-radius: 20px; font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }}
        .sla-fqr {{ background-color: #e3f2fd; color: #1976d2; }}
        .sla-question {{ background-color: #f3e5f5; color: #7b1fa2; }}
        .sla-bug {{ background-color: #ffebee; color: #c62828; }}
        .footer {{ background-color: #2c3e50; color: white; padding: 20px; text-align: center; border-radius: 0 0 8px 8px; }}
        .no-issues {{ text-align: center; padding: 40px; color: #28a745; }}
        .no-issues .icon {{ font-size: 48px; margin-bottom: 15px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚨 Daily SLA Alert Report</h1>
            <div class="status">STATUS: {status_text} | {datetime.now().strftime('%B %d, %Y')}</div>
        </div>
        
        <div class="summary">
            <div class="metrics">
                <div class="metric {'critical' if breaches > 0 else ''}">
                    <div class="metric-value">{total_alerts}</div>
                    <div class="metric-label">Total Alerts</div>
                </div>
                <div class="metric critical">
                    <div class="metric-value">{breaches}</div>
                    <div class="metric-label">Critical Breaches</div>
                </div>
                <div class="metric warning">
                    <div class="metric-value">{near_breaches}</div>
                    <div class="metric-label">Near Breaches</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{report_content['fqr_alerts']}</div>
                    <div class="metric-label">FQR Alerts</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{report_content['question_alerts']}</div>
                    <div class="metric-label">Question Alerts</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{report_content['bug_alerts']}</div>
                    <div class="metric-label">Bug Alerts</div>
                </div>
            </div>
        </div>
"""
        
        # SLA Summary Table by Metric
        html += """
        <div class="section">
            <h2>📊 SLA Performance Summary</h2>
            <table style="width: 100%; border-collapse: collapse; margin: 20px 0; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                <thead>
                    <tr style="background: linear-gradient(135deg, #0078D4, #005a9e); color: white;">
                        <th style="padding: 15px; text-align: left; font-weight: 600;">SLA Metric</th>
                        <th style="padding: 15px; text-align: center; font-weight: 600;">Target</th>
                        <th style="padding: 15px; text-align: center; font-weight: 600;">Total Issues</th>
                        <th style="padding: 15px; text-align: center; font-weight: 600;">Breached</th>
                        <th style="padding: 15px; text-align: center; font-weight: 600;">Near Breach</th>
                        <th style="padding: 15px; text-align: center; font-weight: 600;">Compliance Rate</th>
                    </tr>
                </thead>
                <tbody>"""
        
        # Calculate metrics by SLA type
        sla_metrics = {
            'FQR': {'target': '3 days', 'breached': 0, 'near_breach': 0, 'total': 0},
            'Question': {'target': '30 days', 'breached': 0, 'near_breach': 0, 'total': 0},
            'Bug': {'target': '90 days', 'breached': 0, 'near_breach': 0, 'total': 0}
        }
        
        # Count issues by type - map sla_metric values to display names
        all_alerts = alerts
        for alert in all_alerts:
            metric_type = self._get_display_metric_name(alert.sla_metric)
            
            if metric_type in sla_metrics:
                sla_metrics[metric_type]['total'] += 1
                if hasattr(alert, 'days_overdue') and alert.days_overdue > 0:
                    sla_metrics[metric_type]['breached'] += 1
                elif hasattr(alert, 'days_until_breach') and alert.days_until_breach <= 2:
                    sla_metrics[metric_type]['near_breach'] += 1
        
        # Add rows for each SLA metric
        for metric_name, data in sla_metrics.items():
            total = data['total']
            breached = data['breached']
            near_breach = data['near_breach']
            compliance_rate = ((total - breached) / total * 100) if total > 0 else 100
            
            compliance_color = "#28a745" if compliance_rate >= 95 else "#fd7e14" if compliance_rate >= 80 else "#dc3545"
            row_bg = "#f8f9fa" if metric_name == "Question" else "white"
            
            html += f"""
                    <tr style="background-color: {row_bg}; border-bottom: 1px solid #dee2e6;">
                        <td style="padding: 12px; font-weight: 600; color: #2c3e50;">
                            <span class="sla-metric sla-{metric_name.lower()}">{metric_name}</span>
                        </td>
                        <td style="padding: 12px; text-align: center; color: #6c757d;">{data['target']}</td>
                        <td style="padding: 12px; text-align: center; font-weight: 600;">{total}</td>
                        <td style="padding: 12px; text-align: center;">
                            <span style="color: #dc3545; font-weight: bold; background: #f8d7da; padding: 4px 8px; border-radius: 4px;">{breached}</span>
                        </td>
                        <td style="padding: 12px; text-align: center;">
                            <span style="color: #fd7e14; font-weight: bold; background: #fff3cd; padding: 4px 8px; border-radius: 4px;">{near_breach}</span>
                        </td>
                        <td style="padding: 12px; text-align: center;">
                            <span style="color: {compliance_color}; font-weight: bold; font-size: 16px;">{compliance_rate:.1f}%</span>
                        </td>
                    </tr>"""
        
        html += """
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>🔥 Critical Issues Requiring Immediate Action</h2>
"""
        
        # Group critical issues by SLA metric for better organization
        critical_issues = report_content['summary']['critical_issues']
        if critical_issues:
            # Group by SLA metric
            grouped_critical = {}
            for alert in critical_issues:
                metric = self._get_display_metric_name(alert.sla_metric)
                if metric not in grouped_critical:
                    grouped_critical[metric] = []
                grouped_critical[metric].append(alert)
            
            for metric, metric_alerts in grouped_critical.items():
                html += f"""
            <h3 style="color: #dc3545; border-left: 4px solid #dc3545; padding-left: 15px; margin-top: 30px;">
                {metric} Issues ({len(metric_alerts)} breached)
            </h3>
            <table style="width: 100%; border-collapse: collapse; margin: 15px 0; background: white; border: 1px solid #dc3545; border-radius: 8px; overflow: hidden;">
                <thead>
                    <tr style="background: #dc3545; color: white;">
                        <th style="padding: 12px; text-align: left;">Issue</th>
                        <th style="padding: 12px; text-align: center;">Days Overdue</th>
                        <th style="padding: 12px; text-align: left;">Assignees</th>
                        <th style="padding: 12px; text-align: center;">Created</th>
                    </tr>
                </thead>
                <tbody>"""
                
                for alert in metric_alerts[:15]:  # Limit to 15 per metric
                    assignee_list = self._format_assignees_html(alert.assignees)
                    
                    html += f"""
                    <tr style="border-bottom: 1px solid #f8d7da;">
                        <td style="padding: 12px;">
                            <a href="{alert.url}" style="color: #0078D4; text-decoration: none; font-weight: 600;">#{alert.issue_number}</a>
                            <br><span style="color: #2c3e50; font-size: 14px;">{alert.title[:80]}{'...' if len(alert.title) > 80 else ''}</span>
                        </td>
                        <td style="padding: 12px; text-align: center;">
                            <span style="color: #dc3545; font-weight: bold; font-size: 18px;">{alert.days_overdue}</span>
                        </td>
                        <td style="padding: 12px; color: #6c757d;">{assignee_list}</td>
                        <td style="padding: 12px; text-align: center; color: #6c757d;">{alert.created_at.strftime('%Y-%m-%d')}</td>
                    </tr>"""
                
                html += """
                </tbody>
            </table>"""
        else:
            html += """
            <div class="no-issues">
                <div class="icon">✅</div>
                <h3>No Critical SLA Breaches!</h3>
                <p>All customer-reported issues are within SLA compliance.</p>
            </div>
"""
        
        # Warning Issues Section
        warning_issues = report_content['summary']['warning_issues']
        html += f"""
        </div>
        
        <div class="section">
            <h2>⚠️ Issues Approaching SLA Breach</h2>
"""
        
        if warning_issues:
            # Group warning issues by SLA metric
            grouped_warnings = {}
            for alert in warning_issues:
                metric = self._get_display_metric_name(alert.sla_metric)
                if metric not in grouped_warnings:
                    grouped_warnings[metric] = []
                grouped_warnings[metric].append(alert)
            
            for metric, metric_alerts in grouped_warnings.items():
                html += f"""
            <h3 style="color: #fd7e14; border-left: 4px solid #fd7e14; padding-left: 15px; margin-top: 30px;">
                {metric} Issues ({len(metric_alerts)} approaching breach)
            </h3>
            <table style="width: 100%; border-collapse: collapse; margin: 15px 0; background: white; border: 1px solid #fd7e14; border-radius: 8px; overflow: hidden;">
                <thead>
                    <tr style="background: #fd7e14; color: white;">
                        <th style="padding: 12px; text-align: left;">Issue</th>
                        <th style="padding: 12px; text-align: center;">Days Until Breach</th>
                        <th style="padding: 12px; text-align: left;">Assignees</th>
                        <th style="padding: 12px; text-align: center;">Created</th>
                    </tr>
                </thead>
                <tbody>"""
                
                for alert in metric_alerts[:15]:  # Limit to 15 per metric
                    assignee_list = self._format_assignees(alert.assignees)
                    
                    html += f"""
                    <tr style="border-bottom: 1px solid #fff3cd;">
                        <td style="padding: 12px;">
                            <a href="{alert.url}" style="color: #0078D4; text-decoration: none; font-weight: 600;">#{alert.issue_number}</a>
                            <br><span style="color: #2c3e50; font-size: 14px;">{alert.title[:80]}{'...' if len(alert.title) > 80 else ''}</span>
                        </td>
                        <td style="padding: 12px; text-align: center;">
                            <span style="color: #fd7e14; font-weight: bold; font-size: 18px;">{alert.days_until_breach}</span>
                        </td>
                        <td style="padding: 12px; color: #6c757d;">{assignee_list}</td>
                        <td style="padding: 12px; text-align: center; color: #6c757d;">{alert.created_at.strftime('%Y-%m-%d')}</td>
                    </tr>"""
                
                html += """
                </tbody>
            </table>"""
        else:
            html += """
            <div class="no-issues">
                <div class="icon">✅</div>
                <h3>No Issues Approaching SLA Breach!</h3>
                <p>All issues have sufficient time before SLA deadlines.</p>
            </div>
"""
        
        # Add Actionable Insights Section
        html += f"""
        </div>
        
        <div class="section">
            <h2>💡 Actionable Insights & Recommendations</h2>
            <div style="background: linear-gradient(135deg, #e8f4fd, #f0f8ff); border-radius: 8px; padding: 25px; margin: 20px 0;">
"""
        
        # Generate insights based on the data
        total_breached = breaches
        total_near_breach = near_breaches
        total_managed = total_alerts - total_breached - total_near_breach
        
        if total_breached > 0:
            html += f"""
                <div style="margin-bottom: 20px; padding: 15px; background: #fff3cd; border-left: 4px solid #fd7e14; border-radius: 4px;">
                    <h4 style="color: #856404; margin: 0 0 10px 0;">🚨 Immediate Action Required</h4>
                    <p style="margin: 0; color: #856404;"><strong>{total_breached} issues</strong> have exceeded their SLA deadlines and require immediate attention from team leads and assignees.</p>
                </div>"""
        
        if total_near_breach > 0:
            html += f"""
                <div style="margin-bottom: 20px; padding: 15px; background: #f8d7da; border-left: 4px solid #dc3545; border-radius: 4px;">
                    <h4 style="color: #721c24; margin: 0 0 10px 0;">⏰ Preventive Action Needed</h4>
                    <p style="margin: 0; color: #721c24;"><strong>{total_near_breach} issues</strong> are approaching their SLA deadlines. Consider prioritizing these to prevent future breaches.</p>
                </div>"""
        
        if total_managed > 0:
            html += f"""
                <div style="margin-bottom: 20px; padding: 15px; background: #d4edda; border-left: 4px solid #28a745; border-radius: 4px;">
                    <h4 style="color: #155724; margin: 0 0 10px 0;">✅ Well Managed</h4>
                    <p style="margin: 0; color: #155724;"><strong>{total_managed} issues</strong> are being managed within SLA guidelines. Keep up the excellent work!</p>
                </div>"""
        
        # Add team performance insights
        html += """
                <h4 style="color: #0078D4; margin: 25px 0 15px 0;">📈 Team Performance Recommendations:</h4>
                <ul style="color: #2c3e50; line-height: 1.6; margin: 0; padding-left: 20px;">
"""
        
        # Calculate top priority actions
        if report_content['fqr_alerts'] > 0:
            html += f"<li><strong>FQR Priority:</strong> {report_content['fqr_alerts']} issues need first quality responses within 3 business days</li>"
        
        if report_content['question_alerts'] > 0:
            html += f"<li><strong>Question Backlog:</strong> {report_content['question_alerts']} customer questions require resolution within 30 days</li>"
            
        if report_content['bug_alerts'] > 0:
            html += f"<li><strong>Bug Triage:</strong> {report_content['bug_alerts']} bugs need resolution within 90 days</li>"
        
        # Add resource allocation suggestions
        if total_breached > 5:
            html += "<li><strong>Resource Allocation:</strong> Consider redistributing workload or adding temporary resources to address backlog</li>"
        
        if total_near_breach > 10:
            html += "<li><strong>Process Improvement:</strong> Review triage and assignment processes to prevent future SLA breaches</li>"
        
        html += """
                </ul>
            </div>
        </div>
        
        <div class="footer">
            <p><strong>SLA Definitions:</strong></p>
            <p>🎯 First Quality Response (FQR): 3 business days | 📋 Question Resolution: 30 calendar days | 🐛 Bug Resolution: 90 calendar days</p>
            <p>Report generated on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} by Azure SDK SLA Agent</p>
        </div>
    </div>
</body>
</html>
"""
        
        return html

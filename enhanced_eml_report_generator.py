"""
Enhanced EML Report Generator for SLA Agent with improved categorization

This enhanced version implements team feedback for better SLA reporting:
1. Split reports into "Issues in Play" (green) vs "Backlog" (red)
2. Enhanced assignee highlighting with mailto links
3. Improved visual formatting and color coding
4. Better team focus and ownership visibility
"""

import email
import email.utils
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from collections import defaultdict

from sla_agent.config.settings import Settings
from sla_agent.monitoring.daily_sla_monitor import SLAAlert
from sla_agent.utils.logger import get_logger
from sla_agent.utils.alias_mapper import AliasMapper

logger = get_logger(__name__)


class EnhancedEMLReportGenerator:
    """Generate enhanced SLA reports in EML format with improved categorization."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.alias_mapper = AliasMapper()
        
    def _format_assignees_html(self, assignees: List[str]) -> str:
        """Format assignees with enhanced HTML highlighting and mailto links."""
        if not assignees:
            return '<span style="color: #dc3545; font-weight: bold;">🔄 Unassigned - Needs Owner</span>'
        
        formatted_assignees = []
        for assignee in assignees:
            member = self.alias_mapper.get_member_info(assignee)
            if member:
                email_link = f'<a href="mailto:{member.email}" style="color: #007bff; text-decoration: none;">{member.full_name}</a>'
                formatted_assignees.append(f'👤 @{email_link}')
            else:
                formatted_assignees.append(f'👤 @{assignee}')
        
        return ' | '.join(formatted_assignees)
    
    def _generate_issues_in_play_section(self, issues_in_play: List[SLAAlert]) -> str:
        """Generate HTML for 'Issues in Play' section (YELLOW - Warning)."""
        if not issues_in_play:
            return '''
            <table width="100%" cellpadding="0" cellspacing="0" style="margin: 20px 0; border: 1px solid #28a745;">
                <tr>
                    <td style="background-color: #d4edda; padding: 20px; text-align: center;">
                        <h2 style="margin: 0; color: #155724; font-size: 18px;">✅ Issues with SLA Deadlines Approaching</h2>
                        <p style="margin: 10px 0 0 0; color: #155724;">Great! No issues are currently approaching SLA deadlines.</p>
                    </td>
                </tr>
            </table>
            '''
        
        html = f'''
        <table width="100%" cellpadding="0" cellspacing="0" style="margin: 20px 0; border: 1px solid #ffc107;">
            <tr>
                <td style="background-color: #fff3cd; padding: 20px;">
                    <h2 style="margin: 0 0 10px 0; color: #856404; font-size: 18px;">⚠️ Issues with SLA Deadlines Approaching</h2>
                    <p style="margin: 0; color: #856404;"><strong>{len(issues_in_play)} issues</strong> haven't missed their SLA yet but need attention</p>
                </td>
            </tr>
            <tr>
                <td style="padding: 20px;">
        '''
        
        # Group by SLA metric
        grouped_issues = defaultdict(list)
        for issue in issues_in_play:
            grouped_issues[issue.sla_metric].append(issue)
        
        for sla_metric, metric_issues in grouped_issues.items():
            html += f'''
                    <h3 style="color: #856404; margin: 20px 0 10px 0; font-size: 16px;">📊 {sla_metric.replace('_', ' ').title()} Issues ({len(metric_issues)} approaching deadline)</h3>
                    <table width="100%" cellpadding="8" cellspacing="0" style="border: 1px solid #ddd; margin-bottom: 20px;">
                        <tr style="background-color: #ffeeba;">
                            <th style="padding: 10px; text-align: left; border-bottom: 1px solid #ddd; color: #856404; font-weight: bold;">Issue</th>
                            <th style="padding: 10px; text-align: left; border-bottom: 1px solid #ddd; color: #856404; font-weight: bold;">Days Until Breach</th>
                            <th style="padding: 10px; text-align: left; border-bottom: 1px solid #ddd; color: #856404; font-weight: bold;">Assignees</th>
                        </tr>
            '''
            
            for issue in metric_issues[:10]:  # Show top 10 per metric
                assignees_html = self._format_assignees_html(issue.assignees)
                days_text = f"{issue.days_until_breach} days" if issue.days_until_breach > 1 else "⚠️ 1 day"
                urgency_color = "#dc3545" if issue.days_until_breach <= 1 else "#fd7e14" if issue.days_until_breach <= 2 else "#ffc107"
                
                html += f'''
                        <tr style="background-color: white;">
                            <td style="padding: 10px; border-bottom: 1px solid #ddd; vertical-align: top;">
                                <strong><a href="{issue.url}" style="color: #007bff; text-decoration: none;">#{issue.issue_number}</a></strong><br>
                                <span style="color: #666; font-size: 12px;">{issue.title[:60]}...</span>
                            </td>
                            <td style="padding: 10px; border-bottom: 1px solid #ddd; color: {urgency_color}; font-weight: bold; text-align: center;">
                                ⏰ {days_text}
                            </td>
                            <td style="padding: 10px; border-bottom: 1px solid #ddd;">
                                {assignees_html}
                            </td>
                        </tr>
                '''
            
            html += '    </table>'
        
        html += '''
                </td>
            </tr>
        </table>
        '''
        return html
    
    def _generate_backlog_section(self, backlog_issues: List[SLAAlert]) -> str:
        """Generate HTML for 'Backlog' section (RED)."""
        if not backlog_issues:
            return '''
            <div style="background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%); border-radius: 12px; padding: 25px; margin: 25px 0; box-shadow: 0 4px 12px rgba(40, 167, 69, 0.15); position: relative; overflow: hidden;">
                <div style="position: absolute; top: -10px; right: -10px; width: 60px; height: 60px; background: rgba(255, 255, 255, 0.2); border-radius: 50%; opacity: 0.7;"></div>
                <h2 style="color: #155724; margin-top: 0; font-size: 1.8em; font-weight: 600; text-shadow: 0 1px 2px rgba(0,0,0,0.1);">✅ Backlog - SLA Deadlines Already Missed</h2>
                <p style="color: #155724; font-size: 16px; margin-bottom: 0; line-height: 1.6;">🎉 <strong>Excellent!</strong> No issues have missed their SLA deadlines.</p>
            </div>
            '''
        
        html = '''
        <div style="background: linear-gradient(135deg, #f8d7da 0%, #f1aeb5 100%); border-radius: 12px; padding: 25px; margin: 25px 0; box-shadow: 0 6px 20px rgba(220, 53, 69, 0.25); position: relative; overflow: hidden;">
            <div style="position: absolute; top: -15px; right: -15px; width: 80px; height: 80px; background: rgba(255, 255, 255, 0.15); border-radius: 50%; opacity: 0.8;"></div>
            <div style="position: absolute; bottom: -20px; left: -20px; width: 100px; height: 100px; background: rgba(255, 255, 255, 0.1); border-radius: 50%; opacity: 0.6;"></div>
            <h2 style="color: #721c24; margin-top: 0; font-size: 1.9em; font-weight: 700; text-shadow: 0 2px 4px rgba(0,0,0,0.1); position: relative; z-index: 1;">🔴 Backlog - SLA Deadlines Already Missed</h2>
            <p style="color: #721c24; margin-bottom: 20px; font-size: 16px; position: relative; z-index: 1; line-height: 1.6;"><strong>{count} issues</strong> have already passed their SLA deadlines</p>
        '''.format(count=len(backlog_issues))
        
        # Group by SLA metric
        grouped_backlog = defaultdict(list)
        for issue in backlog_issues:
            grouped_backlog[issue.sla_metric].append(issue)
        
        for sla_metric, metric_issues in grouped_backlog.items():
            html += f'''
            <h3 style="color: #721c24; margin: 20px 0 10px 0;">📈 {sla_metric.replace('_', ' ').title()} Issues ({len(metric_issues)} overdue)</h3>
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
                <thead>
                    <tr style="background-color: #f5c6cb;">
                        <th style="padding: 12px; text-align: left; border: 1px solid #dc3545;">Issue</th>
                        <th style="padding: 12px; text-align: left; border: 1px solid #dc3545;">Days Overdue</th>
                        <th style="padding: 12px; text-align: left; border: 1px solid #dc3545;">Assignees</th>
                    </tr>
                </thead>
                <tbody>
            '''
            
            for issue in metric_issues[:15]:  # Show top 15 per metric
                assignees_html = self._format_assignees_html(issue.assignees)
                days_text = f"{issue.days_overdue} days" if issue.days_overdue > 1 else "1 day"
                severity_color = "#8b0000" if issue.days_overdue > 7 else "#dc3545"
                
                html += f'''
                <tr style="border-bottom: 1px solid #dee2e6;">
                    <td style="padding: 12px; border: 1px solid #dee2e6;">
                        <strong><a href="{issue.url}" style="color: #007bff; text-decoration: none;">#{issue.issue_number}</a></strong><br>
                        <span style="color: #6c757d; font-size: 14px;">{issue.title[:80]}...</span>
                    </td>
                    <td style="padding: 12px; border: 1px solid #dee2e6; color: {severity_color}; font-weight: bold;">
                        🚨 {days_text}
                    </td>
                    <td style="padding: 12px; border: 1px solid #dee2e6;">
                        {assignees_html}
                    </td>
                </tr>
                '''
            
            html += '</tbody></table>'
        
        html += '</div>'
        return html
    
    def _generate_compact_backlog_section(self, backlog_issues: List[SLAAlert]) -> str:
        """Generate compact HTML for 'Backlog' section."""
        if not backlog_issues:
            return ""
        
        # Show only top 10 issues that most recently missed their SLA deadline
        # Sort by how recently they missed SLA (least overdue = most recently missed)
        recently_missed = sorted(backlog_issues, key=lambda x: x.days_overdue)[:10]
        
        html = f'''
        <div style="background-color: #f8d7da; border-radius: 8px; padding: 15px; margin: 10px 0; border: 1px solid #f5c6cb;">
            <h3 style="color: #721c24; margin: 0 0 15px 0; font-size: 18px; font-weight: bold;">🔴 Recent SLA Misses ({len(backlog_issues)} overdue issues)</h3>

            <table style="width: 100%; border-collapse: collapse; border: 1px solid #ddd; border-radius: 4px;">
                <thead>
                    <tr style="background-color: #f5c6cb;">
                        <th style="padding: 8px; text-align: left; border-bottom: 1px solid #ddd; color: #721c24; font-weight: bold;">Issues</th>
                        <th style="padding: 8px; text-align: center; border-bottom: 1px solid #ddd; color: #721c24; font-weight: bold;">Days</th>
                    </tr>
                </thead>
                <tbody>
        '''
        
        for issue in recently_missed:
            html += f'''
            <tr style="background-color: white; border-bottom: 1px solid #eee;">
                <td style="padding: 8px; vertical-align: middle;">
                    <a href="{issue.url}" style="color: #007bff; text-decoration: none; font-weight: bold;">#{issue.issue_number}</a>
                    <span style="color: #666; font-size: 13px; margin-left: 5px;"> - {issue.title[:50]}...</span>
                </td>
                <td style="padding: 8px; color: #dc3545; font-weight: bold; text-align: center;">
                    {issue.days_overdue}d
                </td>
            </tr>
            '''
        
        if len(backlog_issues) > 10:
            html += f'''
            <tr style="background-color: #f8f9fa;">
                <td colspan="2" style="padding: 8px; text-align: center; font-style: italic; color: #6c757d;">
                    ... and {len(backlog_issues) - 10} more overdue issues
                </td>
            </tr>
            '''
        
        html += '''
                </tbody>
            </table>
        </div>
        '''
        
        return html
    
    def _generate_summary_statistics(self, issues_in_play: List[SLAAlert], backlog_issues: List[SLAAlert]) -> str:
        """Generate HTML for summary statistics."""
        total_issues = len(issues_in_play) + len(backlog_issues)
        
        # Calculate SLA health percentage
        sla_health = 0
        if total_issues > 0:
            sla_health = ((total_issues - len(backlog_issues)) / total_issues) * 100
        
        # Count unique assignees
        all_assignees = set()
        for issue in issues_in_play + backlog_issues:
            all_assignees.update(issue.assignees)
        
        health_color = "#28a745" if sla_health >= 80 else "#ffc107" if sla_health >= 60 else "#dc3545"
        
        return f'''
        <table width="100%" cellpadding="0" cellspacing="0" style="margin: 20px 0; border: 1px solid #ddd;">
            <tr>
                <td style="background-color: #f8f9fa; padding: 20px; text-align: center; border-bottom: 1px solid #ddd;">
                    <h2 style="margin: 0; color: #495057; font-size: 20px;">📊 SLA Monitoring Summary</h2>
                </td>
            </tr>
            <tr>
                <td style="padding: 0;">
                    <table width="100%" cellpadding="10" cellspacing="0">
                        <tr>
                            <td width="25%" style="text-align: center; background-color: #f8f9fa; border-right: 1px solid #ddd; padding: 15px;">
                                <div style="font-size: 24px; font-weight: bold; color: #495057;">{total_issues}</div>
                                <div style="font-size: 12px; color: #666;">Total Issues Monitored</div>
                            </td>
                            <td width="25%" style="text-align: center; background-color: #fff3cd; border-right: 1px solid #ddd; padding: 15px;">
                                <div style="font-size: 24px; font-weight: bold; color: #856404;">{len(issues_in_play)}</div>
                                <div style="font-size: 12px; color: #856404;">Issues with SLA Deadlines Approaching</div>
                            </td>
                            <td width="25%" style="text-align: center; background-color: #f8d7da; border-right: 1px solid #ddd; padding: 15px;">
                                <div style="font-size: 24px; font-weight: bold; color: #721c24;">{len(backlog_issues)}</div>
                                <div style="font-size: 12px; color: #721c24;">Backlog Issues</div>
                            </td>
                            <td width="25%" style="text-align: center; background-color: #ffffff; padding: 15px;">
                                <div style="font-size: 24px; font-weight: bold; color: {health_color};">{sla_health:.1f}%</div>
                                <div style="font-size: 12px; color: #666;">SLA Health Score</div>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
        '''
    
    def _generate_action_items(self, issues_in_play: List[SLAAlert], backlog_issues: List[SLAAlert]) -> str:
        """Generate HTML for action items section."""
        if not backlog_issues and not issues_in_play:
            return '''
            <div style="background-color: #d4edda; border: 1px solid #28a745; border-radius: 8px; padding: 15px; margin: 10px 0;">
                <h3 style="color: #155724; margin: 0 0 10px 0; font-size: 18px; font-weight: bold;">✅ Action Items</h3>
                <p style="color: #155724; margin: 0;">🎉 <strong>All clear!</strong> No immediate action required - all SLAs are on track.</p>
            </div>
            '''
        
        html = '''
        <div style="background-color: #cce7ff; border-radius: 8px; padding: 15px; margin: 10px 0; border: 1px solid #007bff;">
            <h3 style="color: #004085; margin: 0 0 10px 0; font-size: 18px; font-weight: bold;">⚡ Action Items</h3>
        '''
        
        if backlog_issues:
            html += f'''
            <div style="background-color: #f8d7da; border-left: 4px solid #dc3545; padding: 10px; margin: 5px 0;">
                <strong style="color: #721c24;">🚨 IMMEDIATE ACTION REQUIRED</strong><br>
                <span style="color: #721c24;">{len(backlog_issues)} issues have already missed their SLA deadlines and need immediate attention.</span>
            </div>
            '''
        
        if issues_in_play:
            html += f'''
            <div style="background-color: #fff3cd; border-left: 4px solid #ffc107; padding: 10px; margin: 5px 0;">
                <strong style="color: #856404;">⚠️ UPCOMING DEADLINES</strong><br>
                <span style="color: #856404;">{len(issues_in_play)} issues are approaching their SLA deadlines in the next few days.</span>
            </div>
            '''
        
        html += '''
            <div style="margin-top: 25px; padding: 20px; background: linear-gradient(135deg, #f3f8ff 0%, #dbeafe 100%); border-radius: 10px; box-shadow: 0 4px 15px rgba(59, 130, 246, 0.1); position: relative; z-index: 1;">
                <h4 style="color: #1e40af; margin-top: 0; font-size: 1.2em; font-weight: 600; text-shadow: 0 1px 2px rgba(0,0,0,0.05);">📋 Recommended Actions:</h4>
                <ul style="color: #1e3a8a; margin: 15px 0; line-height: 1.6; padding-left: 20px;">
                    <li style="margin-bottom: 8px;"><strong>Focus on Issues with SLA Deadlines Approaching:</strong> Prioritize issues that can still meet SLA deadlines</li>
                    <li style="margin-bottom: 8px;"><strong>Check issue type:</strong> Identify if it's question/bug/feature-request (different SLAs apply) and apply the appropriate label</li>
                    <li style="margin-bottom: 8px;"><strong>After addressing:</strong> Apply appropriate labels:
                        <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.5;">
                            <li style="margin-bottom: 4px;"><code style="background: #f8f9fa; padding: 2px 6px; border-radius: 4px; font-family: 'Consolas', monospace; color: #e83e8c;">issue-addressed</code> - Issue has been resolved</li>
                            <li style="margin-bottom: 4px;"><code style="background: #f8f9fa; padding: 2px 6px; border-radius: 4px; font-family: 'Consolas', monospace; color: #e83e8c;">closed</code> - Issue is completely finished</li>  
                            <li style="margin-bottom: 4px;"><code style="background: #f8f9fa; padding: 2px 6px; border-radius: 4px; font-family: 'Consolas', monospace; color: #e83e8c;">needs-author-feedback</code> - Waiting for customer response</li>
                        </ul>
                    </li>
                    <li style="margin-bottom: 8px;"><strong>Review workflow:</strong> <a href="https://eng.ms/docs/products/azure-developer-experience/develop/supporting-sdk-customers/issue-resolution-workflow" style="color: #2563eb; text-decoration: none; font-weight: 500;">Issue Resolution Workflow</a></li>
                    <li><strong>Escalate if needed:</strong> Contact team leads for blocked items</li>
                </ul>
            </div>
        </div>
        '''
        
        return html
    
    async def generate_enhanced_report(
        self, 
        issues_in_play: List[SLAAlert], 
        backlog_issues: List[SLAAlert], 
        filename: str = None
    ) -> str:
        """Generate comprehensive enhanced SLA report in EML format."""
        logger.info("Generating enhanced SLA report...")
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"enhanced_sla_report_{timestamp}.eml"
        
        # Ensure reports directory exists
        reports_dir = Path("reports")
        reports_dir.mkdir(exist_ok=True)
        
        # Create email message
        msg = MIMEMultipart('alternative')
        
        # Email headers with focus on Issues in Play
        msg['From'] = f"Azure SDK SLA Monitor <{self.settings.SMTP_FROM_ADDRESS}>" if hasattr(self.settings, 'SMTP_FROM_ADDRESS') else "Azure SDK SLA Monitor <noreply@azure.com>"
        msg['To'] = ", ".join(self.settings.NOTIFICATION_RECIPIENTS) if hasattr(self.settings, 'NOTIFICATION_RECIPIENTS') else "team@azure.com"
        
        # Subject line focuses on Issues in Play
        if issues_in_play:
            msg['Subject'] = f"SLA Focus Report - Action Needed - {datetime.now().strftime('%Y-%m-%d')}"
        elif backlog_issues:
            msg['Subject'] = f"🔴 {len(backlog_issues)} SLA Issues Overdue - {datetime.now().strftime('%Y-%m-%d')}"
        else:
            msg['Subject'] = f"✅ All SLA Issues Clear - {datetime.now().strftime('%Y-%m-%d')}"
            
        msg['Date'] = email.utils.formatdate(localtime=True)
        msg['Message-ID'] = email.utils.make_msgid()
        
        # Set high priority for Outlook compatibility
        msg['X-Priority'] = '1'
        msg['X-MSMail-Priority'] = 'High'
        msg['Importance'] = 'high'
        
        # Generate HTML content
        html_content = self._generate_html_report(issues_in_play, backlog_issues)
        
        # Generate plain text version
        plain_content = self._generate_plain_text_report(issues_in_play, backlog_issues)
        
        # Attach both versions
        part1 = MIMEText(plain_content, 'plain', 'utf-8')
        part2 = MIMEText(html_content, 'html', 'utf-8')
        
        msg.attach(part1)
        msg.attach(part2)
        
        # Save to file
        output_path = reports_dir / filename
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(msg.as_string())
        
        logger.info(f"Enhanced SLA report saved: {output_path}")
        return str(output_path)
    
    def _generate_html_report(self, issues_in_play: List[SLAAlert], backlog_issues: List[SLAAlert]) -> str:
        """Generate complete HTML report with focus on Issues in Play"""
        current_date = datetime.now().strftime('%Y-%m-%d')
        
        # Generate sections with Issues in Play prioritized
        summary_html = self._generate_summary_statistics(issues_in_play, backlog_issues)
        issues_in_play_html = self._generate_issues_in_play_section(issues_in_play)
        action_items_html = self._generate_action_items(issues_in_play, backlog_issues)
        
        # Backlog section is now secondary/optional based on focus
        backlog_html = self._generate_compact_backlog_section(backlog_issues) if backlog_issues else ""
        
        return f'''
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <title>Azure SDK SLA Report</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.5; color: #333; margin: 0; padding: 0; background-color: #f5f5f5;">
            <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 800px; margin: 20px auto; background-color: white; border: 1px solid #ddd;">
                <!-- Header -->
                <tr>
                    <td style="background-color: #2c5aa0; color: white; padding: 30px; text-align: center;">
                        <h1 style="margin: 0; font-size: 28px; font-weight: bold;">🎯 SLA Focus Report</h1>
                        <p style="margin: 10px 0 0 0; font-size: 16px;">Generated: {current_date}</p>
                    </td>
                </tr>
                
                <!-- Content -->
                <tr>
                    <td style="padding: 15px;">
                        {summary_html}
                        {issues_in_play_html}
                        {action_items_html}
                        {backlog_html}
                    </td>
                </tr>
                
                <!-- Footer -->
                <tr>
                    <td style="background-color: #f8f9fa; padding: 15px; text-align: center; border-top: 1px solid #ddd; font-size: 12px; color: #666;">
                        <div>
                            <strong>Azure SDK SLA Monitor</strong> - This report prioritizes issues that haven't passed their SLA yet and still have a chance to meet deadlines.<br>
                        </div>
                        <div style="margin-bottom: 10px;">
                            <strong>SLA Definitions:</strong><br>
                            🎯 First Quality Response (FQR): 3 business days | 📋 Question Resolution: 30 calendar days | 🐛 Bug Resolution: 90 calendar days
                        </div>
                        <div>
                            Report generated on {datetime.now().strftime('%Y-%m-%d')} by Azure SDK SLA Agent
                        </div>
                    </td>
                </tr>
            </table>
        </body>
        </html>
        '''
    
    def _generate_plain_text_report(self, issues_in_play: List[SLAAlert], backlog_issues: List[SLAAlert]) -> str:
        """Generate plain text version of the report."""
        current_date = datetime.now().strftime('%Y-%m-%d')
        total_issues = len(issues_in_play) + len(backlog_issues)
        
        # Calculate SLA health
        sla_health = 0
        if total_issues > 0:
            sla_health = ((total_issues - len(backlog_issues)) / total_issues) * 100
        
        report = f'''
================================================================================
� AZURE SDK SLA FOCUS REPORT
📋 Focusing on issues that still have a chance to meet SLA deadlines
🗓️ Generated: {current_date}
================================================================================

📊 SLA FOCUS SUMMARY
================================================================================
 Issues with SLA Deadlines Approaching: {len(issues_in_play)}
🔵 Total Issues Monitored: {total_issues}
🔴 Backlog Issues: {len(backlog_issues)}
💚 SLA Health Score: {sla_health:.1f}%

'''
        
        if issues_in_play:
            report += '''
🟢 Issues with SLA Deadlines Approaching
================================================================================
These issues haven't missed their SLA yet but need attention
'''
            for i, issue in enumerate(issues_in_play[:10], 1):
                days_text = f"{issue.days_until_breach} days" if issue.days_until_breach > 1 else "⚠️ 1 day"
                report += f'''
{i}. #{issue.issue_number}: {issue.title[:60]}...
   ⏰ Due in: {days_text}
   Assignees: {", ".join(issue.assignees) if issue.assignees else "Unassigned"}
   🌐 {issue.url}
'''
        
        if backlog_issues:
            # Compact backlog summary - show issues that most recently missed SLA first
            recently_missed = sorted(backlog_issues, key=lambda x: x.days_overdue)[:5]
            report += f'''

🔴 RECENT SLA MISSES ({len(backlog_issues)} overdue)
================================================================================
'''
            for i, issue in enumerate(recently_missed, 1):
                days_text = f"{issue.days_overdue}d"
                report += f'''
{i}. #{issue.issue_number} ({days_text} overdue): {issue.title[:50]}...
'''
            
            if len(backlog_issues) > 5:
                report += f'''
... and {len(backlog_issues) - 5} more overdue issues
'''
        
        report += '''

⚡ ACTION ITEMS
================================================================================
'''
        
        if backlog_issues:
            report += f"🚨 IMMEDIATE ACTION REQUIRED: {len(backlog_issues)} issues need immediate attention\n"
        if issues_in_play:
            report += f"📅 UPCOMING DEADLINES: {len(issues_in_play)} issues approaching deadlines\n"
        if not backlog_issues and not issues_in_play:
            report += "🎉 All clear! No immediate action required - all SLAs are on track.\n"
        
        report += f'''

================================================================================
SLA DEFINITIONS
================================================================================
🎯 First Quality Response (FQR): 3 business days
📋 Question Resolution: 30 calendar days  
🐛 Bug Resolution: 90 calendar days

================================================================================
📋 Azure SDK SLA Monitor
Report generated on {datetime.now().strftime('%Y-%m-%d')} by Azure SDK SLA Agent
================================================================================
'''
        
        return report
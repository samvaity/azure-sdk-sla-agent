#!/usr/bin/env python3
"""
Enhanced SLA Monitor - Improved version based on team feedback

This script implements:
1. Split into "Issues in Play" (green) and "Backlog" (red) sections
2. Better assignee highlighting and tagging
3. Configurable scheduling (weekly recommended)
4. Clear separation of concerns

Key Improvements:
- Issues in Play: Issues that haven't passed SLA deadlines yet
- Backlog: Issues that have already missed SLA deadlines
- Enhanced assignee notifications
- Better visual separation and color coding
- Configurable report frequency

Usage:
    python enhanced_sla_monitor.py
    
Schedule Examples:
    # Weekly on Mondays at 9 AM
    0 9 * * 1 /usr/bin/python3 /path/to/enhanced_sla_monitor.py
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Tuple
from pathlib import Path
from collections import defaultdict

# Add the sla_agent package to the path
sys.path.insert(0, str(Path(__file__).parent))

from sla_agent.config.settings import Settings
from sla_agent.core.github_client import GitHubClient
from sla_agent.core.sla_calculator import SLACalculator
from sla_agent.monitoring.daily_sla_monitor import SLAAlert, DailySLAMonitor
from sla_agent.utils.logger import setup_logging, get_logger
from sla_agent.utils.alias_mapper import AliasMapper

# Import our enhanced EML report generator
sys.path.insert(0, str(Path(__file__).parent))
from enhanced_eml_report_generator import EnhancedEMLReportGenerator

logger = get_logger(__name__)


class EnhancedSLAMonitor:
    """Enhanced SLA Monitor with improved reporting based on team feedback."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.daily_monitor = DailySLAMonitor(settings)
        self.eml_reporter = EnhancedEMLReportGenerator(settings)
        self.alias_mapper = AliasMapper()
    
    async def get_all_sla_alerts(self) -> List[SLAAlert]:
        """Get all SLA alerts using the existing daily monitor logic."""
        logger.info("Running SLA analysis to get all alerts...")
        
        # Use the existing daily monitor to get all SLA alerts
        alerts = await self.daily_monitor.run_daily_check()
        
        logger.info(f"Retrieved {len(alerts)} SLA alerts from daily monitor")
        return alerts
    
    def categorize_issues_by_sla_status(self, alerts: List[SLAAlert]) -> Tuple[List[SLAAlert], List[SLAAlert]]:
        """
        Categorize SLA alerts into 'In Play' and 'Backlog' based on SLA status.
        
        Returns:
            Tuple of (issues_in_play, backlog_issues)
        """
        issues_in_play = []  # Issues that haven't passed SLA yet (GREEN)
        backlog_issues = []  # Issues that have already missed SLA (RED)
        
        for alert in alerts:
            if alert.days_overdue > 0:
                # This issue has missed its SLA deadline - goes to BACKLOG
                backlog_issues.append(alert)
            else:
                # This issue is in play but approaching deadline
                issues_in_play.append(alert)
        
        # Sort by urgency
        issues_in_play.sort(key=lambda x: x.days_until_breach)
        backlog_issues.sort(key=lambda x: x.days_overdue, reverse=True)
        
        logger.info(f"Categorized alerts: {len(issues_in_play)} in play, {len(backlog_issues)} in backlog")
        return issues_in_play, backlog_issues
    
    def format_assignees_with_highlighting(self, assignees: List[str]) -> str:
        """Format assignees with enhanced highlighting for better team focus."""
        if not assignees:
            return "🔄 Unassigned - Needs Owner"
        
        formatted_assignees = []
        for assignee in assignees:
            member = self.alias_mapper.get_member_info(assignee)
            if member:
                # Enhanced highlighting for team members
                formatted_assignees.append(f"👤 @{member.full_name} (mailto:{member.email})")
            else:
                formatted_assignees.append(f"👤 @{assignee}")
        
        return " | ".join(formatted_assignees)
    
    def print_issues_in_play_section(self, issues_in_play: List[SLAAlert]):
        """Print the 'Issues in Play' section (GREEN - not yet missed SLA)."""
        print("\n" + "=" * 80)
        print("🟢 ISSUES IN PLAY - SLA Deadlines Approaching")
        print("These issues haven't missed their SLA yet but need attention")
        print("=" * 80)
        
        if not issues_in_play:
            print("✅ Great! No issues are currently approaching SLA deadlines.")
            return
        
        # Group by SLA metric
        grouped_issues = defaultdict(list)
        for issue in issues_in_play:
            grouped_issues[issue.sla_metric].append(issue)
        
        for sla_metric, metric_issues in grouped_issues.items():
            print(f"\n📊 {sla_metric.replace('_', ' ').title()} Issues ({len(metric_issues)} approaching deadline)")
            print("-" * 60)
            
            for issue in metric_issues[:10]:  # Show top 10 per metric
                assignees = self.format_assignees_with_highlighting(issue.assignees)
                days_text = f"{issue.days_until_breach} days" if issue.days_until_breach > 1 else "⚠️ 1 day"
                
                print(f"🔗 #{issue.issue_number}: {issue.title[:65]}...")
                print(f"   ⏰ Due in: {days_text}")
                print(f"   {assignees}")
                print(f"   🌐 {issue.url}")
                print()
    
    def print_backlog_section(self, backlog_issues: List[SLAAlert]):
        """Print the 'Backlog' section (RED - already missed SLA)."""
        print("\n" + "=" * 80)
        print("🔴 BACKLOG - SLA Deadlines Already Missed")
        print("These issues have already passed their SLA deadlines")
        print("=" * 80)
        
        if not backlog_issues:
            print("🎉 Excellent! No issues have missed their SLA deadlines.")
            return
        
        # Group by SLA metric
        grouped_backlog = defaultdict(list)
        for issue in backlog_issues:
            grouped_backlog[issue.sla_metric].append(issue)
        
        for sla_metric, metric_issues in grouped_backlog.items():
            print(f"\n📈 {sla_metric.replace('_', ' ').title()} Issues ({len(metric_issues)} overdue)")
            print("-" * 60)
            
            for issue in metric_issues[:15]:  # Show top 15 per metric
                assignees = self.format_assignees_with_highlighting(issue.assignees)
                days_text = f"{issue.days_overdue} days" if issue.days_overdue > 1 else "1 day"
                
                print(f"🚨 #{issue.issue_number}: {issue.title[:65]}...")
                print(f"   ⏰ Overdue by: {days_text}")
                print(f"   {assignees}")
                print(f"   🌐 {issue.url}")
                print()
    
    def print_summary_statistics(self, issues_in_play: List[SLAAlert], backlog_issues: List[SLAAlert]):
        """Print summary statistics with focus on Issues in Play."""
        print("\n" + "=" * 80)
        print("📊 ISSUES IN PLAY - SLA FOCUS SUMMARY")
        print("=" * 80)
        
        total_issues = len(issues_in_play) + len(backlog_issues)
        
        print(f"� Issues in Play (PRIMARY FOCUS): {len(issues_in_play)}")
        print(f"� Total Issues Monitored: {total_issues}")
        print(f"🔴 Backlog Issues (Secondary): {len(backlog_issues)}")
        
        # Calculate SLA health percentage
        if total_issues > 0:
            sla_health = ((total_issues - len(backlog_issues)) / total_issues) * 100
            print(f"💚 SLA Health Score: {sla_health:.1f}%")
        
        # Show assignee statistics
        all_assignees = set()
        for issue in issues_in_play + backlog_issues:
            all_assignees.update(issue.assignees)
        
        print(f"👥 Team Members Involved: {len(all_assignees)}")
        
        # Emphasize focus on Issues in Play
        if issues_in_play:
            print(f"\n🎯 FOCUS FIRST: {len(issues_in_play)} issues still have a chance to meet SLA!")
        if backlog_issues:
            print(f"� Secondary: {len(backlog_issues)} issues already missed deadlines")
        
        print(f"🔧 Workflow Reminder: Check question/bug/feature-request type → address → label with 'issue-addressed'/'closed'/'needs-author-feedback'")
    
    async def generate_enhanced_report(self):
        """Generate the enhanced SLA report with improved categorization."""
        try:
            print("🔍 Analyzing SLA status for all monitored issues...")
            
            # Get all SLA alerts using existing logic
            alerts = await self.get_all_sla_alerts()
            
            if not alerts:
                print("✅ No SLA alerts found - all issues are compliant!")
                return 0
            
            # Categorize alerts by SLA status
            issues_in_play, backlog_issues = self.categorize_issues_by_sla_status(alerts)
            
            # Print the enhanced report
            self.print_summary_statistics(issues_in_play, backlog_issues)
            self.print_issues_in_play_section(issues_in_play)
            self.print_backlog_section(backlog_issues)
            
            # Generate and save email report
            if issues_in_play or backlog_issues:
                await self.generate_email_report(issues_in_play, backlog_issues)
            
            print(f"\n✅ Enhanced SLA monitoring complete!")
            print(f"📧 Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Return exit code based on results
            return 1 if backlog_issues else 0
            
        except Exception as e:
            logger.error(f"Error in enhanced SLA monitoring: {str(e)}")
            print(f"❌ Error: {str(e)}")
            return 1
    
    async def generate_email_report(self, issues_in_play: List[SLAAlert], backlog_issues: List[SLAAlert]):
        """Generate enhanced email report with new categorization."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"enhanced_sla_alert_{timestamp}.eml"
            
            # Use the enhanced EML generator with new categorization
            report_path = await self.eml_reporter.generate_enhanced_report(
                issues_in_play, backlog_issues, filename
            )
            
            logger.info(f"Enhanced email report saved: {report_path}")
            print(f"📧 Enhanced email report saved: {report_path}")
            
        except Exception as e:
            logger.error(f"Error generating enhanced email report: {str(e)}")
            print(f"❌ Error generating email report: {str(e)}")


def check_github_auth():
    """Check if GitHub CLI authentication is available."""
    try:
        import subprocess
        result = subprocess.run(['gh', 'auth', 'status'], capture_output=True, text=True, timeout=10)
        return result.returncode == 0
    except:
        return False


async def main():
    """Main entry point for enhanced SLA monitoring."""
    print("=" * 80)
    print("🎯 ISSUES IN PLAY - AZURE SDK SLA MONITOR")
    print("📋 Focus on issues that still have a chance to meet SLA")
    print(f"🗓️  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Check for GitHub CLI authentication
    if not check_github_auth():
        print("❌ Error: GitHub CLI authentication not found")
        print("Please authenticate with: gh auth login")
        print("Then verify with: gh auth status")
        sys.exit(1)
    
    try:
        # Initialize settings and logging
        settings = Settings()
        setup_logging(settings.LOG_LEVEL)
        
        # Create enhanced monitor and run
        monitor = EnhancedSLAMonitor(settings)
        exit_code = await monitor.generate_enhanced_report()
        
        # Provide scheduling recommendation
        print("\n" + "=" * 80)
        print("📅 SCHEDULING & WORKFLOW RECOMMENDATION:")
        print("• Run this weekly (Mondays) to focus on 'Issues in Play' that can still meet SLA")
        print("• When assigned an issue: Check type (question/bug/feature-request) for correct SLA")
        print("• After addressing: Apply 'issue-addressed' or 'closed' or 'needs-author-feedback'")
        print("• Workflow docs: https://eng.ms/docs/products/azure-developer-experience/develop/supporting-sdk-customers/issue-resolution-workflow")
        print("Example cron job: 0 9 * * 1 /path/to/enhanced_sla_monitor.py")
        print("=" * 80)
        
        sys.exit(exit_code)
        
    except KeyboardInterrupt:
        print("\n⏹️  Enhanced monitoring cancelled by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error in enhanced monitor: {str(e)}")
        print(f"❌ Unexpected error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
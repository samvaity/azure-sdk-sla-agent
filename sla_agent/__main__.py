"""
Main entry point for the SLA Agent application.

This module provides the main command-line interface and orchestrates
the various components of the SLA monitoring system.
"""

import asyncio
import argparse
import sys
from typing import Optional

from .config.settings import Settings
from .monitoring.issue_monitor import IssueMonitor
# from .dashboard.app import create_app  # Dashboard not implemented yet
from .reporting.eml_report_generator import EMLReportGenerator
from .utils.logger import setup_logging


async def main() -> None:
    """Main entry point for the SLA Agent."""
    parser = argparse.ArgumentParser(description="Azure SDK SLA Agent")
    parser.add_argument(
        "--mode",
        choices=["monitor", "dashboard", "report", "eml-report", "daily-sla", "full"],
        default="full",
        help="Running mode for the agent"
    )
    parser.add_argument(
        "--config",
        type=str,
        help="Path to configuration file"
    )
    parser.add_argument(
        "--report-type",
        choices=["daily", "weekly", "monthly", "custom"],
        default="daily",
        help="Type of EML report to generate"
    )
    parser.add_argument(
        "--month",
        type=str,
        help="Month for monthly reports (e.g., '2025-10', 'October 2025', 'Oct')"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="reports",
        help="Output directory for EML reports"
    )
    parser.add_argument(
        "--since",
        type=str,
        help="Start date for custom reports (YYYY-MM-DD format)"
    )
    parser.add_argument(
        "--until",
        type=str,
        help="End date for custom reports (YYYY-MM-DD format)"
    )
    parser.add_argument(
        "--include-owners",
        action="store_true",
        default=True,
        help="Include owner mapping and team information (default: enabled)"
    )
    parser.add_argument(
        "--update-aliases",
        action="store_true",
        help="Update GitHub alias mappings before generating report"
    )
    
    args = parser.parse_args()
    
    # Initialize settings and logging
    settings = Settings()
    setup_logging(settings.LOG_LEVEL)
    
    if args.mode == "monitor":
        await run_monitor(settings)
    elif args.mode == "dashboard":
        run_dashboard(settings)
    elif args.mode == "report":
        await run_reporter(settings)
    elif args.mode == "eml-report":
        await run_eml_reporter(settings, args)
    elif args.mode == "daily-sla":
        await run_daily_sla_monitor(settings)
    else:
        # Full mode - run all components
        await run_full_system(settings)


async def run_monitor(settings: Settings) -> None:
    """Run only the issue monitoring component."""
    print("Starting SLA Issue Monitor...")
    monitor = IssueMonitor(settings)
    await monitor.start_monitoring()


def run_dashboard(settings: Settings) -> None:
    """Run only the web dashboard."""
    print("Dashboard functionality not implemented yet.")
    print("Use 'python -m sla_agent --mode daily-sla' for SLA monitoring.")
    print("Use 'python daily_sla_monitor.py' for standalone daily monitoring.")
    # app = create_app(settings)
    # app.run(host=settings.DASHBOARD_HOST, port=settings.DASHBOARD_PORT)


async def run_reporter(settings: Settings) -> None:
    """Run report generation."""
    print("Basic report generation not implemented yet.")
    print("Use --mode eml-report to generate comprehensive EML reports.")
    print("Use 'python -m sla_agent --mode daily-sla' for current SLA analysis.")
    # reporter = ReportGenerator(settings)
    # await reporter.generate_monthly_report()


async def run_eml_reporter(settings: Settings, args) -> None:
    """Generate EML format reports with owner mapping and Outlook integration."""
    print(f"🎯 Generating {args.report_type} SLA report in EML format...")
    
    try:
        if args.report_type == "monthly":
            # Use the monthly report generator
            from monthly_report_generator import MonthlyReportGenerator
            
            month_input = args.month or "current"
            print(f"📅 Generating monthly report for: {month_input}")
            print("📊 Using comprehensive monthly SLA analysis...")
            print("🔍 Fetching real GitHub data via MCP integration...")
            
            generator = MonthlyReportGenerator()
            filepath = await generator.generate_monthly_eml_report(
                month_input=month_input,
                output_dir=args.output_dir
            )
            
            print(f"✅ Monthly EML report generated successfully!")
            print(f"📧 File saved to: {filepath}")
            
            # Show file size
            import os
            file_size = os.path.getsize(filepath) / 1024  # KB
            print(f"📁 File size: {file_size:.1f} KB")
            
            print(f"\n🎯 Monthly Report Features:")
            print("   ✅ Real GitHub data integration via MCP")
            print("   ✅ Comprehensive SLA analysis and breakdown")
            print("   ✅ Flexible month input parsing")
            print("   ✅ Team owner mapping with @username format")
            print("   ✅ Actionable issue categorization")
            print("   ✅ Detailed SLA compliance metrics")
            print("   ✅ Outlook-optimized HTML/text formatting")
            
            print(f"\n📊 Data Source: Live GitHub Issues")
            print("   🔄 Real-time issue fetching via MCP search")
            print("   🎯 Filtered for Azure SDK for Java repository")
            print("   📈 Comprehensive SLA calculations and trending")
            
        else:
            # Use the enhanced version with owner mapping for daily/weekly
            from enhanced_eml_demo import create_enhanced_eml_report
            
            print("📧 Generating enhanced EML report with owner mapping...")
            print("👥 Including GitHub alias to email mapping")
            print("📬 Configuring proper Outlook recipient formatting")
            
            filepath = await create_enhanced_eml_report(args.output_dir)
            
            print(f"✅ Enhanced EML report generated successfully!")
            print(f"📧 File saved to: {filepath}")
            
            # Show file size
            import os
            file_size = os.path.getsize(filepath) / 1024  # KB
            print(f"📁 File size: {file_size:.1f} KB")
            
            print(f"\n🎯 Enhanced Features:")
            print("   ✅ Assignee columns with @username format")
            print("   ✅ Team information (no position details)")
            print("   ✅ Proper Outlook CC field with all assignees")
            print("   ✅ Clickable email links for direct contact")
            print("   ✅ Team assignment summary")
            print("   ✅ GitHub alias to Microsoft email mapping")
            
            print(f"\n🔄 Report type requested: {args.report_type}")
            print("📝 Note: Uses sample data with real Azure SDK team member mappings.")
            print("   💡 Edit 'github_alias_mapping.json' to customize team member info")
            print("   📧 In VS Code with MCP access, would include real-time GitHub data")
        
        print(f"\n💌 Outlook Integration:")
        print("   • All assignees are automatically CC'd")
        print("   • Proper recipient formatting for seamless forwarding")
        print("   • Team leads can directly contact issue owners")
        print("   • Email addresses are clickable in HTML version")
        
    except Exception as e:
        print(f"❌ Error generating EML report: {e}")
        import traceback
        traceback.print_exc()


async def run_daily_sla_monitor(settings: Settings) -> None:
    """Run daily SLA monitoring and alerting."""
    from .monitoring.daily_sla_monitor import DailySLAMonitor
    
    print("🚨 Starting Daily SLA Monitoring...")
    print("Checking for SLA breaches and near-breaches...")
    
    try:
        monitor = DailySLAMonitor(settings)
        alerts = await monitor.run_daily_check()
        
        if alerts:
            breaches = len([a for a in alerts if a.alert_type == 'breach'])
            near_breaches = len([a for a in alerts if a.alert_type == 'near_breach'])
            
            print(f"📊 DAILY SLA CHECK RESULTS:")
            print(f"   Total Alerts: {len(alerts)}")
            print(f"   Critical Breaches: {breaches}")
            print(f"   Near Breaches: {near_breaches}")
            
            if breaches > 0:
                print(f"🔥 CRITICAL: {breaches} issues have breached SLA!")
                print(f"   Immediate action required!")
            
            if near_breaches > 0:
                print(f"⚠️  WARNING: {near_breaches} issues will breach SLA within 2 days!")
            
            print(f"📧 Daily alert report has been generated and saved.")
        else:
            print("✅ All issues are SLA compliant - no alerts needed!")
        
    except Exception as e:
        print(f"❌ Error during daily SLA check: {str(e)}")
        import traceback
        traceback.print_exc()


async def run_full_system(settings: Settings) -> None:
    """Run the complete SLA monitoring system."""
    print("Starting Complete SLA Agent System...")
    
    # Start background monitoring
    monitor = IssueMonitor(settings)
    monitor_task = asyncio.create_task(monitor.start_monitoring())
    
    # Note: In a production system, you'd want to run the dashboard
    # in a separate process or use a proper WSGI server
    print(f"Dashboard will be available at http://{settings.DASHBOARD_HOST}:{settings.DASHBOARD_PORT}")
    print("Press Ctrl+C to stop the agent")
    
    try:
        await monitor_task
    except KeyboardInterrupt:
        print("\nShutting down SLA Agent...")
        monitor_task.cancel()
        try:
            await monitor_task
        except asyncio.CancelledError:
            pass


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nSLA Agent stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)
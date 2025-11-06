#!/usr/bin/env python3
"""
Daily SLA Monitor - Standalone script for automated daily SLA monitoring.

This script can be scheduled to run daily (e.g., via cron, Windows Task Scheduler)
to check for SLA breaches and near-breaches, sending alert emails when needed.

Usage:
    python daily_sla_monitor.py
    
Schedule Examples:
    # Linux/Mac cron (run daily at 9 AM)
    0 9 * * * /usr/bin/python3 /path/to/daily_sla_monitor.py
    
    # Windows Task Scheduler
    - Set to run daily at 9:00 AM
    - Program: python.exe
    - Arguments: daily_sla_monitor.py
    - Start in: C:\path\to\sla-agent
"""

import asyncio
import sys
import os
from datetime import datetime
from pathlib import Path

# Add the sla_agent package to the path
sys.path.insert(0, str(Path(__file__).parent))

from sla_agent.config.settings import Settings
from sla_agent.monitoring.daily_sla_monitor import DailySLAMonitor
from sla_agent.utils.logger import setup_logging, get_logger

logger = get_logger(__name__)


async def main():
    """Main entry point for daily SLA monitoring."""
    print("=" * 60)
    print("🚨 AZURE SDK SLA AGENT - DAILY MONITORING")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    try:
        # Initialize settings and logging
        settings = Settings()
        setup_logging(settings.LOG_LEVEL)
        
        logger.info("Starting daily SLA monitoring check...")
        
        # Create and run daily monitor
        monitor = DailySLAMonitor(settings)
        alerts = await monitor.run_daily_check()
        
        # Display results
        if alerts:
            breaches = [a for a in alerts if a.alert_type == 'breach']
            near_breaches = [a for a in alerts if a.alert_type == 'near_breach']
            
            print(f"\n📊 DAILY SLA CHECK RESULTS:")
            print(f"   Total Alerts: {len(alerts)}")
            print(f"   Critical Breaches: {len(breaches)}")
            print(f"   Near Breaches: {len(near_breaches)}")
            
            # Show details of critical breaches
            if breaches:
                print(f"\n🔥 CRITICAL SLA BREACHES:")
                for alert in breaches[:5]:  # Show top 5 most critical
                    assignees = ', '.join(alert.assignees) if alert.assignees else 'Unassigned'
                    print(f"   #{alert.issue_number}: {alert.title[:50]}...")
                    print(f"       SLA: {alert.sla_metric.replace('_', ' ').title()}")
                    print(f"       Overdue: {alert.days_overdue} days")
                    print(f"       Assignees: {assignees}")
                    print(f"       URL: {alert.url}")
                    print()
            
            # Show near breaches
            if near_breaches:
                print(f"⚠️  ISSUES APPROACHING SLA BREACH:")
                for alert in near_breaches[:5]:  # Show top 5 warnings
                    assignees = ', '.join(alert.assignees) if alert.assignees else 'Unassigned'
                    print(f"   #{alert.issue_number}: {alert.title[:50]}...")
                    print(f"       SLA: {alert.sla_metric.replace('_', ' ').title()}")
                    print(f"       Days until breach: {alert.days_until_breach}")
                    print(f"       Assignees: {assignees}")
                    print(f"       URL: {alert.url}")
                    print()
            
            print(f"📧 Alert report has been generated and saved to reports/")
            
            # Exit with non-zero code if there are breaches (for monitoring systems)
            if breaches:
                print(f"⚠️  Exiting with code 1 due to {len(breaches)} SLA breaches")
                sys.exit(1)
                
        else:
            print("✅ ALL ISSUES ARE SLA COMPLIANT!")
            print("   No alerts needed - great job team! 🎉")
        
        print(f"\n📋 SLA MONITORING SUMMARY:")
        print(f"   - First Quality Response (FQR): 3 business days")
        print(f"   - Question Resolution: 30 calendar days")
        print(f"   - Bug Resolution: 90 calendar days")
        print(f"   - Warning threshold: 2 days before breach")
        
        logger.info("Daily SLA monitoring completed successfully")
        
    except Exception as e:
        print(f"❌ ERROR: Daily SLA monitoring failed!")
        print(f"   {str(e)}")
        logger.error(f"Daily SLA monitoring error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(2)
    
    print("=" * 60)
    print("🏁 Daily SLA monitoring completed")
    print("=" * 60)


def setup_scheduled_monitoring():
    """Show instructions for setting up scheduled monitoring."""
    print("""
📅 SETTING UP AUTOMATED DAILY MONITORING

LINUX/MAC (using cron):
1. Open terminal and run: crontab -e
2. Add this line to run daily at 9 AM:
   0 9 * * * cd /path/to/sla-agent && python3 daily_sla_monitor.py >> logs/daily_sla.log 2>&1

WINDOWS (using Task Scheduler):
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger: Daily at 9:00 AM
4. Set action: Start a program
   - Program: python.exe
   - Arguments: daily_sla_monitor.py
   - Start in: C:\\path\\to\\sla-agent

DOCKER/KUBERNETES:
1. Create a CronJob with this script
2. Set schedule: "0 9 * * *" (daily at 9 AM)
3. Mount configuration and output directories

GITHUB ACTIONS:
1. Create .github/workflows/daily-sla.yml
2. Set schedule: cron: '0 9 * * *'
3. Run this script in the workflow
""")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--setup":
        setup_scheduled_monitoring()
    else:
        asyncio.run(main())
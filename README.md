# Azure SDK SLA Agent ✅ Production Ready

An autonomous Python agent that monitors and improves SLA reporting for Azure SDK repositories, focusing on tracking and enhancing three key metrics:

- **FQR (First Quality Response)**: Response within 3 business days
- **30-day Question Resolution**: Questions closed within 30 days  
- **90-day Bug Resolution**: Bugs closed within 90 days

## 🎯 Production Status

**Date**: October 30, 2025  
**Status**: Production Ready  
**Version**: Enhanced SLA Monitoring v2.0 (EML-Only)

### Quick Start Commands
```bash
# Generate daily SLA report as EML file
python enhanced_sla_monitor.py

# Run Issues in Play focused monitoring
python issues_in_play_monitor.py

# Demo the enhanced monitor
python demo_enhanced_monitor.py
```

## ✨ Key Features

- 🔍 **Real-time GitHub Issue Monitoring**: Continuously tracks new issues and their status
- 🎯 **Issues in Play Focus**: Prioritizes actionable issues that can still meet SLA
- 📊 **SLA Performance Tracking**: Visual tracking of SLA compliance metrics
- 📧 **EML Report Generation**: Creates Outlook-compatible email files for manual forwarding
- 🤖 **Intelligent Issue Classification**: Automatically categorizes bugs, questions, and features
- 📈 **Comprehensive Reporting**: Daily and monthly SLA performance reports with real GitHub data
- � **No SMTP Required**: Simplified EML-only approach eliminates authentication issues

## 🚀 Quick Start Setup

### Prerequisites
- **Python 3.8+** installed on your system
- **GitHub Personal Access Token** with repo access

### Installation Steps

```bash
# Clone the repository
git clone https://github.com/samvaity/azure-sdk-sla-agent.git
cd azure-sdk-sla-agent

# Create virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:  
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template and configure
copy .env.example .env  # Windows
cp .env.example .env    # Linux/Mac
```

### Configuration

#### Step 1: Get GitHub Personal Access Token

1. **Go to GitHub Settings**: https://github.com/settings/tokens
2. **Click "Generate new token (classic)"**
3. **Configure Token**:
   - **Name**: `SLA Agent - Azure SDK Monitoring`
   - **Expiration**: 90 days recommended
   - **Scopes**: Select these permissions:
     - ✅ `repo` (Full control of private repositories)
     - ✅ `read:org` (Read org and team membership)
4. **Copy Token**: Save it immediately (you won't see it again!)

#### Step 2: Configure Environment

Edit `.env` with your settings:

```env
# GitHub Configuration - REQUIRED
GITHUB_TOKEN=ghp_your_actual_github_token_here
GITHUB_REPO=Azure/azure-sdk-for-java
GITHUB_ORG=Azure

# EML Generation Settings  
EML_FROM_EMAIL=sla-agent@azure.microsoft.com
EML_TO_EMAIL=your-email@outlook.com

# Optional: SLA Deadlines
FQR_DEADLINE_DAYS=3
QUESTION_DEADLINE_DAYS=30
BUG_DEADLINE_DAYS=90
```

#### Step 3: Configure Team Alias Mapping

Copy and configure the team alias mapping file:

```bash
# Copy example file
cp github_alias_mapping.json.example github_alias_mapping.json

# Edit with your team members
# Map GitHub usernames to email addresses for team response detection
```

Example `github_alias_mapping.json` structure:
```json
{
  "github-username1": "team.member1@microsoft.com",
  "github-username2": "team.member2@microsoft.com",
  "team-lead": "team.lead@microsoft.com"
}
```

#### Step 4: Test Your Setup

```bash
# Test GitHub connection
python -c "
from sla_agent.core.github_client import GitHubClient
from sla_agent.config.settings import Settings
settings = Settings()
client = GitHubClient(settings)
print('✅ GitHub connection successful!')
"

# Generate test EML report
python enhanced_sla_monitor.py
# Look for EML file in reports/ directory
## 📊 Usage & Features

### Main Commands

```bash
# Generate daily SLA report as EML file (MAIN USAGE)
python enhanced_sla_monitor.py

# Run Issues in Play focused monitoring  
python issues_in_play_monitor.py

# Demo the enhanced monitor with sample data
python demo_enhanced_monitor.py
```

### What It Does

**SLA Metrics Tracked**:
1. **First Quality Response (FQR)**: 3 business days for initial response
2. **Question Resolution**: 30 calendar days to close questions  
3. **Bug Resolution**: 90 calendar days to close bugs

**EML Report Generation**:
- Creates Outlook-compatible `.eml` files in `reports/` directory
- Double-click EML files to open in Outlook
- Forward manually to team members
- **No SMTP setup required** - eliminates authentication issues

### 🎯 Issues in Play Focus

> "Focus the email on issues that are in play - they still have a chance to meet SLA"

**Implementation**:
- **Email Subject**: `🟢 2 Issues in Play - SLA Action Needed - 2025-10-30`
- **Priority Structure**: Issues in Play section appears first
- **Compact Backlog**: Secondary/condensed view of past-due items
- **Action Focus**: Emphasizes actionable issues over historical data

**Report Structure**:
1. **Issues in Play** (PRIMARY FOCUS) - Green highlighting
2. **Backlog** (Compact view) - Past-due items
3. **Footer Message**: "Focus on Issues in Play first for maximum SLA impact"

## 📁 Project Structure

```
sla-agent/
├── 🎯 Main Entry Points
│   ├── enhanced_sla_monitor.py     # Daily SLA monitoring (MAIN)
│   ├── issues_in_play_monitor.py  # Issues in Play focused monitoring  
│   ├── demo_enhanced_monitor.py   # Demo with sample data
│   └── daily_sla_monitor.py       # Alternative daily monitor
│
├── 📦 Core Package (sla_agent/)
│   ├── config/
│   │   └── settings.py             # EML-only configuration
│   ├── core/
│   │   ├── github_client.py        # GitHub API integration
│   │   ├── issue_classifier.py     # Issue categorization 
│   │   ├── sla_calculator.py       # SLA metrics calculation
│   │   ├── business_days.py        # Business day calculations
│   │   ├── mcp_integration.py      # Simplified GitHub integration
│   │   └── simple_github.py        # Basic GitHub client
│   ├── monitoring/
│   │   ├── issue_monitor.py        # Legacy issue monitoring
│   │   └── daily_sla_monitor.py    # Daily monitoring module
│   ├── reporting/
│   │   ├── eml_report_generator.py # EML report generation (CORE)
│   │   └── email_notifier.py       # Notification logging (SMTP disabled)
│   ├── data/
│   │   └── database.py             # Data management
│   └── utils/
│       ├── alias_mapper.py         # GitHub alias resolution
│       └── logger.py               # Logging system
│
├── 📊 Reports Directory
│   └── reports/                    # Generated EML files
│
├── ⚙️ Configuration
│   ├── .env                        # Your settings
│   ├── .env.example               # Template
│   ├── requirements.txt           # Dependencies
│   └── github_alias_mapping.json  # Alias mappings
│
└── 📋 Documentation
    └── README.md                   # This file (consolidated)
```

## 🔧 Troubleshooting

### Common Issues

**GitHub API Issues**:
```bash
# Test GitHub connection
python -c "
from sla_agent.config.settings import Settings
settings = Settings()
print(f'GitHub Token: {settings.GITHUB_TOKEN[:8]}...')
print(f'Repository: {settings.GITHUB_REPO}')
"
```

**EML File Not Generated**:
- Check `reports/` directory
- Verify GitHub token has `repo` and `read:org` permissions  
- Run with verbose logging: `python enhanced_sla_monitor.py --debug`

**No Issues Found**:
- Verify repository has customer-reported issues
- Check date filters in the monitor
- Confirm issue labels and classifications

### Development

**File Structure**:
- Main logic: `enhanced_sla_monitor.py` 
- Report generation: `sla_agent/reporting/eml_report_generator.py`
- Issue processing: `sla_agent/core/sla_calculator.py`

**Key Features**:
- ✅ **EML-Only Generation** - No SMTP authentication required
- ✅ **Issues in Play Focus** - Prioritizes actionable items  
- ✅ **Real GitHub Data** - Live repository monitoring
- ✅ **Production Ready** - Simplified and reliable

---

**📧 Questions?** Check the generated EML files in `reports/` directory and open them in Outlook for full functionality!

## Monthly Reporting Features

The SLA Agent includes comprehensive monthly reporting with the following capabilities:

### 📊 Real GitHub Data Integration
- **Live Issue Fetching**: Real-time GitHub issue retrieval via MCP integration
- **Smart Filtering**: Automatically filters Azure SDK for Java repository issues
- **Comprehensive Analysis**: Includes both created and updated issues for the month

### 🎯 Flexible Month Input
Supports multiple month input formats:
- Full format: `"October 2025"`, `"November 2025"`
- Abbreviated: `"Oct 2025"`, `"Nov 2025"`  
- Numeric: `"2025-10"`, `"2025-11"`
- Month only: `"October"`, `"Nov"` (uses current year)
- Current month: `"current"` or no input

### 📧 Outlook Integration
- **EML Format**: Standard email format for seamless Outlook integration
- **Team Owner Mapping**: GitHub usernames mapped to Microsoft emails
- **@Username Display**: Clean assignee format with @username
- **Auto CC**: All assignees automatically CC'd for direct contact
- **HTML/Text Versions**: Both rich HTML and plain text versions included

### 📈 Comprehensive SLA Analysis
- **SLA Compliance**: Detailed percentage and breakdown analysis
- **Issue Classification**: Bugs, questions, feature requests with SLA tracking
- **Assignment Status**: Assigned vs unassigned issue analysis
- **Customer Impact**: Customer-reported vs internal issue categorization
- **Actionable Insights**: Past SLA issues requiring immediate attention

For detailed documentation, see [MONTHLY_REPORTING.md](MONTHLY_REPORTING.md).

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.
"""
Settings and configuration management for the SLA Agent.

This module handles all configuration loading from environment variables
and provides a centralized settings object for the application.
"""

import os
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Main settings class for the SLA Agent application."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra='allow'
    )
    
    # GitHub Configuration
    GITHUB_TOKEN: Optional[str] = Field(default="not-required-using-mcp", description="GitHub personal access token (not required with MCP)")
    GITHUB_REPO: str = Field(default="Azure/azure-sdk-for-java", description="Target GitHub repository")
    GITHUB_ORG: str = Field(default="Azure", description="GitHub organization")
    
    # EML File Generation Configuration (Email sending removed)
    EML_FROM_EMAIL: str = Field(default="sla-agent@azure.microsoft.com", description="From address for generated EML files")
    EML_TO_EMAIL: str = Field(default="", description="Default recipient for generated EML files")
    
    # Dashboard Configuration
    DASHBOARD_HOST: str = Field(default="localhost", description="Dashboard host address")
    DASHBOARD_PORT: int = Field(default=8080, description="Dashboard port number")
    SECRET_KEY: str = Field(default="dev-secret-key", description="Flask secret key")
    
    # SLA Configuration
    FQR_DEADLINE_DAYS: int = Field(default=3, description="First Quality Response deadline in business days")
    QUESTION_DEADLINE_DAYS: int = Field(default=30, description="Question resolution deadline in days")
    BUG_DEADLINE_DAYS: int = Field(default=90, description="Bug resolution deadline in days")
    
    # Issue Filtering Configuration
    ISSUE_OWNER_TYPE: str = Field(default="SDK", description="Owner type for issue filtering: SDK, Service, CXP, or empty for all")
    
    # EML Generation Configuration  
    GENERATE_EML_FILES: bool = Field(default=True, description="Generate EML files for manual forwarding")
    M365_FROM_EMAIL: Optional[str] = Field(default=None, description="From email address for M365 emails")
    M365_TO_EMAIL: Optional[str] = Field(default=None, description="To email address for M365 emails")
    M365_TENANT_ID: Optional[str] = Field(default=None, description="Microsoft 365 tenant ID")
    SEND_EMAIL_ALERTS: bool = Field(default=True, description="Enable email alerts for SLA breaches")
    ALERT_ON_BREACH_ONLY: bool = Field(default=False, description="Only send alerts for actual breaches, not near-breaches")
    
    # Database Configuration
    DATABASE_URL: str = Field(default="sqlite:///sla_agent.db", description="Database connection URL")
    
    # Logging Configuration
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FILE: str = Field(default="logs/sla_agent.log", description="Log file path")
    
    # Report Configuration
    OUTPUT_DIR: str = Field(default="reports", description="Output directory for reports")
    EMAIL_FROM: str = Field(default="sla-agent@azure.microsoft.com", description="From email address for reports")
    EMAIL_TO: str = Field(default="azure-sdk-team@microsoft.com", description="To email address for reports")
    
    # Repository Configuration
    GITHUB_REPOSITORY: str = Field(default="Azure/azure-sdk-for-java", description="GitHub repository in owner/repo format")
    
    # Monitoring Configuration
    MONITOR_INTERVAL_MINUTES: int = Field(default=15, description="Issue monitoring interval in minutes")
    REPORT_GENERATION_HOUR: int = Field(default=9, description="Daily report generation hour (24h format)")
    
    # Business Days Configuration (for SLA calculations)
    BUSINESS_DAYS_ONLY: bool = Field(default=True, description="Calculate SLA using business days only")
    EXCLUDE_WEEKENDS: bool = Field(default=True, description="Exclude weekends from SLA calculations")
    BUSINESS_DAYS: List[int] = Field(default=[0, 1, 2, 3, 4], description="Business days (0=Monday, 6=Sunday)")
    HOLIDAYS_COUNTRY: str = Field(default="US", description="Country code for holiday calculations")
    
    @property
    def notification_email_list(self) -> List[str]:
        """Parse notification emails from comma-separated string."""
        if not self.NOTIFICATION_EMAILS:
            return []
        return [email.strip() for email in self.NOTIFICATION_EMAILS.split(",") if email.strip()]
    
    @property
    def github_repo_full_name(self) -> str:
        """Get the full repository name in format 'owner/repo'."""
        if "/" in self.GITHUB_REPO:
            return self.GITHUB_REPO
        return f"{self.GITHUB_ORG}/{self.GITHUB_REPO}"
    
    def validate_required_settings(self) -> None:
        """Validate that all required settings are present."""
        required_fields = ["GITHUB_TOKEN"]  # Email sending removed - only GitHub token needed
        missing_fields = []
        
        for field in required_fields:
            if not getattr(self, field, None):
                missing_fields.append(field)
        
        if missing_fields:
            raise ValueError(f"Missing required configuration: {', '.join(missing_fields)}")
    
    def create_logs_directory(self) -> None:
        """Create logs directory if it doesn't exist."""
        log_dir = os.path.dirname(self.LOG_FILE)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)


# Create the global settings instance
settings = Settings()
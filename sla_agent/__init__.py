"""
Azure SDK SLA Agent

An autonomous agent that monitors and improves SLA reporting for Azure SDK repositories.
"""

__version__ = "1.0.0"
__author__ = "SLA Agent Team"
__email__ = "sla-agent@company.com"

from .config.settings import Settings
from .core.github_client import GitHubClient
from .core.sla_calculator import SLACalculator
from .core.issue_classifier import IssueClassifier

__all__ = [
    "Settings",
    "GitHubClient", 
    "SLACalculator",
    "IssueClassifier",
]
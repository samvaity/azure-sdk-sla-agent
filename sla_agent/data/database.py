"""
Database management for storing issue data and monitoring state.

This module provides database operations for the SLA monitoring system.
"""

import asyncio
from datetime import datetime, timezone
from typing import List, Dict, Optional, Any
import json

from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.sqlite import JSON

from ..config.settings import Settings
from ..utils.logger import get_logger

logger = get_logger(__name__)

Base = declarative_base()


class Issue(Base):
    """Database model for GitHub issues."""
    __tablename__ = 'issues'
    
    id = Column(Integer, primary_key=True)
    number = Column(Integer, unique=True, nullable=False, index=True)
    title = Column(String(500), nullable=False)
    body = Column(Text)
    state = Column(String(20), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), nullable=False)
    closed_at = Column(DateTime(timezone=True))
    author = Column(String(100), nullable=False)
    author_association = Column(String(50))
    assignees = Column(JSON)  # List of assignee usernames
    labels = Column(JSON)     # List of label names
    comments_count = Column(Integer, default=0)
    first_response_at = Column(DateTime(timezone=True))
    first_response_author = Column(String(100))
    url = Column(String(500))
    is_customer_reported = Column(Boolean, default=False, index=True)
    milestone = Column(String(200))
    
    # SLA-related fields
    issue_type = Column(String(50))        # bug, question, feature_request, etc.
    priority = Column(String(20))          # critical, high, medium, low
    sla_deadline = Column(DateTime(timezone=True))
    sla_met = Column(Boolean)
    response_quality_score = Column(Float)
    
    # Metadata
    last_updated = Column(DateTime(timezone=True), default=datetime.utcnow)


class MonitoringState(Base):
    """Database model for storing monitoring system state."""
    __tablename__ = 'monitoring_state'
    
    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class SLAMetric(Base):
    """Database model for storing SLA metrics by month."""
    __tablename__ = 'sla_metrics'
    
    id = Column(Integer, primary_key=True)
    year = Column(Integer, nullable=False, index=True)
    month = Column(Integer, nullable=False, index=True)
    
    # FQR metrics
    fqr_total = Column(Integer, default=0)
    fqr_met = Column(Integer, default=0)
    fqr_percentage = Column(Float, default=0.0)
    
    # Question resolution metrics
    questions_total = Column(Integer, default=0)
    questions_met = Column(Integer, default=0)
    questions_percentage = Column(Float, default=0.0)
    
    # Bug resolution metrics
    bugs_total = Column(Integer, default=0)
    bugs_met = Column(Integer, default=0)
    bugs_percentage = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class DatabaseManager:
    """Manages database operations for the SLA monitoring system."""
    
    def __init__(self, settings: Settings):
        """Initialize database manager with settings."""
        self.settings = settings
        self.engine = create_engine(
            settings.DATABASE_URL,
            echo=False,  # Set to True for SQL debugging
            future=True
        )
        self.SessionLocal = sessionmaker(bind=self.engine)
    
    async def initialize(self) -> None:
        """Initialize the database and create tables."""
        logger.info("Initializing database...")
        
        try:
            # Create all tables
            Base.metadata.create_all(self.engine)
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    async def store_issue(self, issue_data: Dict) -> None:
        """Store or update an issue in the database."""
        try:
            with self.SessionLocal() as session:
                # Check if issue already exists
                existing_issue = session.query(Issue).filter(
                    Issue.number == issue_data["number"]
                ).first()
                
                if existing_issue:
                    # Update existing issue
                    self._update_issue_from_data(existing_issue, issue_data)
                    existing_issue.last_updated = datetime.now(timezone.utc)
                else:
                    # Create new issue
                    issue = Issue()
                    self._update_issue_from_data(issue, issue_data)
                    session.add(issue)
                
                session.commit()
                
        except Exception as e:
            logger.error(f"Error storing issue #{issue_data.get('number')}: {e}")
            raise
    
    def _update_issue_from_data(self, issue: Issue, issue_data: Dict) -> None:
        """Update issue model from issue data dictionary."""
        issue.number = issue_data["number"]
        issue.title = issue_data["title"]
        issue.body = issue_data.get("body", "")
        issue.state = issue_data["state"]
        issue.created_at = issue_data["created_at"]
        issue.updated_at = issue_data["updated_at"]
        issue.closed_at = issue_data.get("closed_at")
        issue.author = issue_data["author"]
        issue.author_association = issue_data.get("author_association")
        issue.assignees = issue_data.get("assignees", [])
        issue.labels = issue_data.get("labels", [])
        issue.comments_count = issue_data.get("comments_count", 0)
        issue.first_response_at = issue_data.get("first_response_at")
        issue.first_response_author = issue_data.get("first_response_author")
        issue.url = issue_data.get("url")
        issue.is_customer_reported = issue_data.get("is_customer_reported", False)
        issue.milestone = issue_data.get("milestone")
    
    async def get_open_issues(self) -> List[Dict]:
        """Get all open issues from the database."""
        try:
            with self.SessionLocal() as session:
                issues = session.query(Issue).filter(Issue.state == "open").all()
                return [self._issue_to_dict(issue) for issue in issues]
        except Exception as e:
            logger.error(f"Error getting open issues: {e}")
            return []
    
    async def get_issues_by_month(self, year: int, month: int) -> List[Dict]:
        """Get issues created in a specific month."""
        try:
            with self.SessionLocal() as session:
                from sqlalchemy import extract
                
                issues = session.query(Issue).filter(
                    extract('year', Issue.created_at) == year,
                    extract('month', Issue.created_at) == month
                ).all()
                
                return [self._issue_to_dict(issue) for issue in issues]
        except Exception as e:
            logger.error(f"Error getting issues for {year}-{month}: {e}")
            return []
    
    def _issue_to_dict(self, issue: Issue) -> Dict:
        """Convert Issue model to dictionary."""
        return {
            "number": issue.number,
            "title": issue.title,
            "body": issue.body,
            "state": issue.state,
            "created_at": issue.created_at,
            "updated_at": issue.updated_at,
            "closed_at": issue.closed_at,
            "author": issue.author,
            "author_association": issue.author_association,
            "assignees": issue.assignees or [],
            "labels": issue.labels or [],
            "comments_count": issue.comments_count,
            "first_response_at": issue.first_response_at,
            "first_response_author": issue.first_response_author,
            "url": issue.url,
            "is_customer_reported": issue.is_customer_reported,
            "milestone": issue.milestone,
            "issue_type": issue.issue_type,
            "priority": issue.priority,
            "sla_deadline": issue.sla_deadline,
            "sla_met": issue.sla_met,
            "response_quality_score": issue.response_quality_score
        }
    
    async def update_last_check_time(self, timestamp: datetime) -> None:
        """Update the last monitoring check timestamp."""
        await self._set_monitoring_state("last_check_time", timestamp.isoformat())
    
    async def get_last_check_time(self) -> Optional[datetime]:
        """Get the last monitoring check timestamp."""
        value = await self._get_monitoring_state("last_check_time")
        if value:
            return datetime.fromisoformat(value.replace('Z', '+00:00'))
        return None
    
    async def _set_monitoring_state(self, key: str, value: str) -> None:
        """Set a monitoring state value."""
        try:
            with self.SessionLocal() as session:
                state = session.query(MonitoringState).filter(
                    MonitoringState.key == key
                ).first()
                
                if state:
                    state.value = value
                    state.updated_at = datetime.now(timezone.utc)
                else:
                    state = MonitoringState(
                        key=key,
                        value=value,
                        updated_at=datetime.now(timezone.utc)
                    )
                    session.add(state)
                
                session.commit()
        except Exception as e:
            logger.error(f"Error setting monitoring state {key}: {e}")
    
    async def _get_monitoring_state(self, key: str) -> Optional[str]:
        """Get a monitoring state value."""
        try:
            with self.SessionLocal() as session:
                state = session.query(MonitoringState).filter(
                    MonitoringState.key == key
                ).first()
                
                return state.value if state else None
        except Exception as e:
            logger.error(f"Error getting monitoring state {key}: {e}")
            return None
    
    async def store_sla_metrics(self, year: int, month: int, metrics_dict: Dict) -> None:
        """Store SLA metrics for a specific month."""
        try:
            with self.SessionLocal() as session:
                # Check if metrics already exist for this month
                existing = session.query(SLAMetric).filter(
                    SLAMetric.year == year,
                    SLAMetric.month == month
                ).first()
                
                if existing:
                    # Update existing metrics
                    self._update_sla_metric_from_dict(existing, metrics_dict)
                    existing.updated_at = datetime.now(timezone.utc)
                else:
                    # Create new metrics
                    metric = SLAMetric(year=year, month=month)
                    self._update_sla_metric_from_dict(metric, metrics_dict)
                    session.add(metric)
                
                session.commit()
        except Exception as e:
            logger.error(f"Error storing SLA metrics for {year}-{month}: {e}")
    
    def _update_sla_metric_from_dict(self, metric: SLAMetric, data: Dict) -> None:
        """Update SLA metric model from dictionary."""
        fqr_data = data.get("fqr", {})
        metric.fqr_total = fqr_data.get("total", 0)
        metric.fqr_met = fqr_data.get("met", 0)
        metric.fqr_percentage = fqr_data.get("percentage", 0.0)
        
        questions_data = data.get("questions", {})
        metric.questions_total = questions_data.get("total", 0)
        metric.questions_met = questions_data.get("met", 0)
        metric.questions_percentage = questions_data.get("percentage", 0.0)
        
        bugs_data = data.get("bugs", {})
        metric.bugs_total = bugs_data.get("total", 0)
        metric.bugs_met = bugs_data.get("met", 0)
        metric.bugs_percentage = bugs_data.get("percentage", 0.0)
    
    async def get_monitoring_statistics(self) -> Dict:
        """Get monitoring system statistics."""
        try:
            with self.SessionLocal() as session:
                total_issues = session.query(Issue).count()
                open_issues = session.query(Issue).filter(Issue.state == "open").count()
                customer_issues = session.query(Issue).filter(
                    Issue.is_customer_reported == True
                ).count()
                
                return {
                    "total_issues": total_issues,
                    "open_issues": open_issues,
                    "customer_reported_issues": customer_issues,
                    "closed_issues": total_issues - open_issues
                }
        except Exception as e:
            logger.error(f"Error getting monitoring statistics: {e}")
            return {}
    
    async def health_check(self) -> bool:
        """Perform a database health check."""
        try:
            with self.SessionLocal() as session:
                # Simple query to test connectivity
                session.query(Issue).first()
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    async def close(self) -> None:
        """Close database connections."""
        logger.info("Closing database connections")
        self.engine.dispose()
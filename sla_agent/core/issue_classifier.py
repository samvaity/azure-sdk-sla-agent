"""
Issue classification logic for determining issue types and priorities.

This module provides intelligent classification of GitHub issues to 
determine if they are bugs, questions, feature requests, etc.
"""

import re
from typing import Dict, List, Optional, Tuple
from enum import Enum

from ..utils.logger import get_logger

logger = get_logger(__name__)


class IssueType(Enum):
    """Enumeration of issue types for SLA classification."""
    BUG = "bug"
    QUESTION = "question" 
    FEATURE_REQUEST = "feature_request"
    ENHANCEMENT = "enhancement"
    DOCUMENTATION = "documentation"
    TASK = "task"
    UNKNOWN = "unknown"


class IssuePriority(Enum):
    """Enumeration of issue priorities."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class IssueClassifier:
    """Classifies GitHub issues based on various signals."""
    
    def __init__(self):
        """Initialize the issue classifier with classification rules."""
        self._setup_classification_rules()
    
    def _setup_classification_rules(self) -> None:
        """Set up the classification rules and patterns."""
        
        # Label-based classification (most reliable)
        self.label_mappings = {
            IssueType.BUG: [
                "bug", "defect", "error", "issue", "problem", "regression",
                "broken", "fails", "failure", "crash", "exception"
            ],
            IssueType.QUESTION: [
                "question", "help", "support", "guidance", "how-to",
                "documentation", "clarification", "usage"
            ],
            IssueType.FEATURE_REQUEST: [
                "feature", "enhancement", "improvement", "request",
                "new-feature", "feature-request", "rfe"
            ],
            IssueType.DOCUMENTATION: [
                "documentation", "docs", "readme", "guide", "tutorial",
                "examples", "wiki"
            ]
        }
        
        # Title/body keywords for content-based classification
        self.content_patterns = {
            IssueType.BUG: [
                r"\b(bug|error|exception|crash|fail|broken|not\s+work)",
                r"\b(throws?\s+\w*exception|stack\s+trace|error\s+message)",
                r"\b(unexpected\s+behavior|doesn\'t\s+work|not\s+working)",
                r"\b(regression|broke|breaking)"
            ],
            IssueType.QUESTION: [
                r"\b(how\s+to|how\s+do\s+i|how\s+can\s+i|what\s+is)",
                r"\b(question|help|support|guidance|clarification)",
                r"\b(possible\s+to|way\s+to|best\s+practice)",
                r"^(how|what|why|when|where|can\s+i|is\s+it)"
            ],
            IssueType.FEATURE_REQUEST: [
                r"\b(feature\s+request|new\s+feature|enhancement)",
                r"\b(would\s+like|wish|want|need|could\s+you)",
                r"\b(implement|add\s+support|support\s+for)",
                r"\b(improvement|enhance|extend)"
            ]
        }
        
        # Priority indicators
        self.priority_patterns = {
            IssuePriority.CRITICAL: [
                r"\b(critical|urgent|blocking|showstopper|production)",
                r"\b(crash|data\s+loss|security|vulnerability)",
                r"\b(immediately|asap|emergency)"
            ],
            IssuePriority.HIGH: [
                r"\b(high\s+priority|important|significant)",
                r"\b(performance|slow|timeout|memory\s+leak)",
                r"\b(major|severe|serious)"
            ],
            IssuePriority.LOW: [
                r"\b(nice\s+to\s+have|minor|cosmetic|trivial)",
                r"\b(documentation|typo|formatting)",
                r"\b(low\s+priority|when\s+time\s+permits)"
            ]
        }
    
    def classify_issue(self, issue_data: Dict) -> Tuple[IssueType, IssuePriority]:
        """
        Classify an issue based on its content and metadata.
        
        Args:
            issue_data: Dictionary containing issue information
            
        Returns:
            Tuple of (IssueType, IssuePriority)
        """
        issue_type = self._classify_type(issue_data)
        priority = self._classify_priority(issue_data)
        
        return issue_type, priority
    
    def _classify_type(self, issue_data: Dict) -> IssueType:
        """Classify the type of issue."""
        
        # First, check labels (most reliable)
        labels = issue_data.get("labels", [])
        label_based_type = self._classify_by_labels(labels)
        if label_based_type != IssueType.UNKNOWN:
            return label_based_type
        
        # Then check title and body content
        title = issue_data.get("title", "").lower()
        body = issue_data.get("body", "").lower()
        content = f"{title} {body}"
        
        content_based_type = self._classify_by_content(content)
        if content_based_type != IssueType.UNKNOWN:
            return content_based_type
        
        # Default classification based on customer reporting status
        is_customer_reported = issue_data.get("is_customer_reported", False)
        if is_customer_reported:
            # Customer-reported issues are more likely to be questions or bugs
            if self._contains_question_indicators(content):
                return IssueType.QUESTION
            else:
                return IssueType.BUG
        
        return IssueType.UNKNOWN
    
    def _classify_by_labels(self, labels: List[str]) -> IssueType:
        """Classify issue type based on labels."""
        label_names = [label.lower() for label in labels]
        
        # Priority order: exact label matches first
        # 1. Check for exact "question" label (highest priority for SLA)
        if "question" in label_names:
            return IssueType.QUESTION
            
        # 2. Check for exact "bug" label
        if "bug" in label_names:
            return IssueType.BUG
            
        # 3. Check for exact "feature-request" or related labels
        if any(label in label_names for label in ["feature-request", "feature", "enhancement"]):
            return IssueType.FEATURE_REQUEST
            
        # 4. Fallback to keyword matching in label text
        label_text = " ".join(label_names)
        for issue_type, keywords in self.label_mappings.items():
            for keyword in keywords:
                if keyword in label_text:
                    return issue_type
        
        return IssueType.UNKNOWN
    
    def _classify_by_content(self, content: str) -> IssueType:
        """Classify issue type based on title and body content."""
        scores = {issue_type: 0 for issue_type in IssueType}
        
        for issue_type, patterns in self.content_patterns.items():
            for pattern in patterns:
                matches = len(re.findall(pattern, content, re.IGNORECASE | re.MULTILINE))
                scores[issue_type] += matches
        
        # Return the type with the highest score
        if max(scores.values()) > 0:
            return max(scores, key=scores.get)
        
        return IssueType.UNKNOWN
    
    def _classify_priority(self, issue_data: Dict) -> IssuePriority:
        """Classify the priority of an issue."""
        
        # Check labels first
        labels = issue_data.get("labels", [])
        label_text = " ".join(labels).lower()
        
        # Look for explicit priority labels
        if any(p in label_text for p in ["critical", "urgent", "p0", "high-priority"]):
            return IssuePriority.CRITICAL
        elif any(p in label_text for p in ["high", "important", "p1"]):
            return IssuePriority.HIGH
        elif any(p in label_text for p in ["low", "minor", "p3", "nice-to-have"]):
            return IssuePriority.LOW
        
        # Check content patterns
        title = issue_data.get("title", "").lower()
        body = issue_data.get("body", "").lower()
        content = f"{title} {body}"
        
        for priority, patterns in self.priority_patterns.items():
            for pattern in patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    return priority
        
        # Default to medium priority
        return IssuePriority.MEDIUM
    
    def _contains_question_indicators(self, content: str) -> bool:
        """Check if content contains question indicators."""
        question_patterns = [
            r"\?",  # Contains question mark
            r"^(how|what|why|when|where|can\s+i|is\s+it\s+possible)",
            r"\b(how\s+to|how\s+do\s+i|what\s+is|why\s+is)"
        ]
        
        for pattern in question_patterns:
            if re.search(pattern, content, re.IGNORECASE | re.MULTILINE):
                return True
        
        return False
    
    def get_sla_deadline_days(self, issue_type: IssueType, priority: IssuePriority) -> Optional[int]:
        """
        Get the SLA deadline in days for a given issue type and priority.
        
        Args:
            issue_type: The classified issue type
            priority: The classified priority
            
        Returns:
            Number of days for SLA deadline, or None if no SLA applies
        """
        # Define SLA rules based on type and priority
        sla_rules = {
            IssueType.BUG: {
                IssuePriority.CRITICAL: 1,  # 1 day for critical bugs
                IssuePriority.HIGH: 3,      # 3 days for high priority bugs  
                IssuePriority.MEDIUM: 90,   # 90 days for medium bugs
                IssuePriority.LOW: 90,      # 90 days for low priority bugs
            },
            IssueType.QUESTION: {
                IssuePriority.CRITICAL: 1,
                IssuePriority.HIGH: 3,
                IssuePriority.MEDIUM: 30,   # 30 days for questions
                IssuePriority.LOW: 30,
            },
            IssueType.FEATURE_REQUEST: {
                # Feature requests typically don't have strict SLA deadlines
                IssuePriority.CRITICAL: 30,
                IssuePriority.HIGH: 90,
                IssuePriority.MEDIUM: None,
                IssuePriority.LOW: None,
            }
        }
        
        return sla_rules.get(issue_type, {}).get(priority)
    
    def should_apply_fqr_sla(self, issue_data: Dict) -> bool:
        """
        Determine if First Quality Response SLA should apply to an issue.
        
        Args:
            issue_data: Issue information dictionary
            
        Returns:
            True if FQR SLA applies, False otherwise
        """
        # FQR SLA applies to customer-reported issues
        is_customer_reported = issue_data.get("is_customer_reported", False)
        
        # Skip if it's a pull request
        if issue_data.get("pull_request"):
            return False
        
        # Skip if issue is already closed
        if issue_data.get("state") == "closed":
            return False
            
        # Skip if there's already a response
        if issue_data.get("first_response_at"):
            return False
            
        return is_customer_reported
    
    def get_response_quality_score(self, response_text: str) -> float:
        """
        Score the quality of a response on a scale of 0-1.
        
        Args:
            response_text: The response text to evaluate
            
        Returns:
            Quality score between 0 and 1
        """
        if not response_text or len(response_text.strip()) < 10:
            return 0.0
        
        score = 0.0
        
        # Length indicators (longer responses tend to be more helpful)
        text_length = len(response_text.strip())
        if text_length > 50:
            score += 0.2
        if text_length > 200:
            score += 0.2
        
        # Quality indicators
        quality_indicators = [
            r"\b(thank\s+you|thanks)",  # Politeness
            r"\b(please|could\s+you)",  # Courtesy
            r"\b(documentation|docs|guide|example)",  # References
            r"\b(try|attempt|suggest|recommend)",  # Actionable advice
            r"```|`[^`]+`",  # Code examples
            r"https?://[^\s]+",  # Links to resources
        ]
        
        for pattern in quality_indicators:
            if re.search(pattern, response_text, re.IGNORECASE):
                score += 0.1
        
        # Negative indicators
        negative_indicators = [
            r"\b(duplicate|dup)\b",  # Just marking as duplicate
            r"^(closing|closed)\b",  # Just closing without explanation
            r"\b(wont\s*fix|will\s*not\s*fix)\b",  # Dismissive
        ]
        
        for pattern in negative_indicators:
            if re.search(pattern, response_text, re.IGNORECASE):
                score -= 0.2
        
        # Ensure score is between 0 and 1
        return max(0.0, min(1.0, score))
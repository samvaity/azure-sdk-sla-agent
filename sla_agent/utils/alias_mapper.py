"""
GitHub Alias to Email Mapping Configuration

This module provides mapping between GitHub usernames and email addresses
for proper Outlook tagging and notifications in SLA reports.
"""

from typing import Dict, Optional, List
from dataclasses import dataclass
import json
import os

@dataclass
class TeamMember:
    """Team member information for SLA reporting."""
    github_alias: str
    email: str
    full_name: str
    
class AliasMapper:
    """Maps GitHub aliases to email addresses and team information."""
    
    def __init__(self, mapping_file: str = "github_alias_mapping.json"):
        self.mapping_file = mapping_file
        self.members: Dict[str, TeamMember] = {}
        self.load_mappings()
    
    def load_mappings(self):
        """Load GitHub alias mappings from JSON file."""
        try:
            if os.path.exists(self.mapping_file):
                with open(self.mapping_file, 'r') as f:
                    data = json.load(f)
                    
                for alias, info in data.items():
                    self.members[alias.lower()] = TeamMember(
                        github_alias=alias,
                        email=info.get('email', f'{alias}@microsoft.com'),
                        full_name=info.get('full_name', alias)
                    )
            else:
                # Create default mappings for Azure SDK team
                self.create_default_mappings()
                
        except Exception as e:
            print(f"Warning: Could not load alias mappings: {e}")
            self.create_default_mappings()
    
    def create_default_mappings(self):
        """Create default mappings for common Azure SDK team members."""
        default_mappings = {
            # Sample Azure SDK team members (replace with real ones)
            "vcolin7": {
                "email": "vcolin@microsoft.com",
                "full_name": "Victor Colin"
            },
            "saragluna": {
                "email": "sagluna@microsoft.com", 
                "full_name": "Sara Luna"
            },
            "alzimmermsft": {
                "email": "alzimmer@microsoft.com",
                "full_name": "Alan Zimmer"
            },
            "conniey": {
                "email": "conniey@microsoft.com",
                "full_name": "Connie Yau"
            },
            "lmolkova": {
                "email": "lmolkova@microsoft.com",
                "full_name": "Liudmila Molkova"
            },
            "joshfree": {
                "email": "joshfree@microsoft.com",
                "full_name": "Josh Free"
            },
            "anuchandy": {
                "email": "anuchandy@microsoft.com",
                "full_name": "Anubhav Sharma"
            }
        }
        
        # Convert to TeamMember objects
        for alias, info in default_mappings.items():
            self.members[alias.lower()] = TeamMember(
                github_alias=alias,
                email=info['email'],
                full_name=info['full_name']
            )
        
        # Save default mappings to file
        self.save_mappings()
    
    def save_mappings(self):
        """Save current mappings to JSON file."""
        try:
            data = {}
            for alias, member in self.members.items():
                data[member.github_alias] = {
                    "email": member.email,
                    "full_name": member.full_name
                }
            
            with open(self.mapping_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            print(f"Warning: Could not save alias mappings: {e}")
    
    def get_member_info(self, github_alias: str) -> Optional[TeamMember]:
        """Get team member info by GitHub alias."""
        return self.members.get(github_alias.lower())
    
    def get_email(self, github_alias: str) -> str:
        """Get email address for a GitHub alias."""
        member = self.get_member_info(github_alias)
        if member:
            return member.email
        
        # Fallback: generate Microsoft email
        return f"{github_alias}@microsoft.com"
    
    def get_full_name(self, github_alias: str) -> str:
        """Get full name for a GitHub alias."""
        member = self.get_member_info(github_alias)
        return member.full_name if member else github_alias
    
    def get_outlook_recipient(self, github_alias: str) -> str:
        """Get properly formatted Outlook recipient."""
        member = self.get_member_info(github_alias)
        if member:
            return f"{member.full_name} <{member.email}>"
        return f"{github_alias} <{github_alias}@microsoft.com>"
    
    def get_team_members_by_team(self, team: str) -> List[TeamMember]:
        """Get all members of a specific team."""
        return [member for member in self.members.values() if member.team == team]
    
    def add_member(self, github_alias: str, email: str, full_name: str, 
                   team: str = "Azure SDK", role: str = "Engineer"):
        """Add a new team member mapping."""
        self.members[github_alias.lower()] = TeamMember(
            github_alias=github_alias,
            email=email,
            full_name=full_name,
            team=team,
            role=role
        )
        self.save_mappings()

# Global alias mapper instance
alias_mapper = AliasMapper()

def get_owner_info(github_alias: str) -> Dict[str, str]:
    """Get owner information for SLA reporting."""
    member = alias_mapper.get_member_info(github_alias)
    
    if member:
        return {
            "github_alias": member.github_alias,
            "email": member.email,
            "full_name": member.full_name,
            "team": member.team,
            "role": member.role,
            "outlook_recipient": alias_mapper.get_outlook_recipient(github_alias)
        }
    
    # Fallback for unknown aliases
    return {
        "github_alias": github_alias,
        "email": f"{github_alias}@microsoft.com",
        "full_name": github_alias,
        "team": "Unknown",
        "role": "Unknown",
        "outlook_recipient": f"{github_alias} <{github_alias}@microsoft.com>"
    }

def get_assignees_info(assignees: List[str]) -> List[Dict[str, str]]:
    """Get information for multiple assignees."""
    return [get_owner_info(assignee) for assignee in assignees if assignee]

def format_assignees_for_outlook(assignees: List[str]) -> str:
    """Format assignees list for Outlook email."""
    if not assignees:
        return "Unassigned"
    
    recipients = [alias_mapper.get_outlook_recipient(assignee) for assignee in assignees]
    return "; ".join(recipients)
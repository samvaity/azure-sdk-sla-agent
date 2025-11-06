"""
GitHub Alias Mapping Management Utility

This utility helps manage the GitHub alias to email mappings
for enhanced SLA reporting with proper Outlook integration.
"""

import json
import os
from typing import Dict, Any

def load_mappings(filename: str = "github_alias_mapping.json") -> Dict[str, Any]:
    """Load current mappings from file."""
    if os.path.exists(filename):
        with open(filename, 'r') as f:
            return json.load(f)
    return {}

def save_mappings(mappings: Dict[str, Any], filename: str = "github_alias_mapping.json"):
    """Save mappings to file."""
    with open(filename, 'w') as f:
        json.dump(mappings, f, indent=2)

def add_team_member():
    """Interactive function to add a new team member."""
    print("\n➕ Add New Team Member")
    print("-" * 30)
    
    github_alias = input("GitHub username: ").strip()
    if not github_alias:
        print("❌ GitHub username is required")
        return
    
    full_name = input(f"Full name (default: {github_alias}): ").strip() or github_alias
    email = input(f"Email address (default: {github_alias}@microsoft.com): ").strip() or f"{github_alias}@microsoft.com"
    team = input("Team (default: Azure SDK Java): ").strip() or "Azure SDK Java"
    role = input("Role (default: Engineer): ").strip() or "Engineer"
    
    # Load current mappings
    mappings = load_mappings()
    
    # Add new member
    mappings[github_alias] = {
        "email": email,
        "full_name": full_name,
        "team": team,
        "role": role
    }
    
    # Save updated mappings
    save_mappings(mappings)
    
    print(f"✅ Added {full_name} ({github_alias}) to team mappings")
    print(f"📧 Email: {email}")
    print(f"👥 Team: {team} | Role: {role}")

def list_team_members():
    """List all current team members."""
    mappings = load_mappings()
    
    if not mappings:
        print("❌ No team members found. Run with --add to add members.")
        return
    
    print(f"\n👥 Current Team Members ({len(mappings)})")
    print("=" * 60)
    
    for github_alias, info in sorted(mappings.items()):
        print(f"🧑‍💻 {info['full_name']} (@{github_alias})")
        print(f"   📧 {info['email']}")
        print(f"   👥 {info['team']} | {info['role']}")
        print()

def update_team_member():
    """Interactive function to update an existing team member."""
    mappings = load_mappings()
    
    if not mappings:
        print("❌ No team members found. Run with --add to add members.")
        return
    
    print("\n✏️  Update Team Member")
    print("-" * 30)
    
    print("Current team members:")
    for i, alias in enumerate(sorted(mappings.keys()), 1):
        print(f"{i}. {alias} ({mappings[alias]['full_name']})")
    
    try:
        choice = int(input("\nSelect member number to update: ")) - 1
        aliases = sorted(mappings.keys())
        
        if 0 <= choice < len(aliases):
            github_alias = aliases[choice]
            current = mappings[github_alias]
            
            print(f"\nUpdating {github_alias} ({current['full_name']})")
            print("Leave blank to keep current value:")
            
            full_name = input(f"Full name ({current['full_name']}): ").strip() or current['full_name']
            email = input(f"Email ({current['email']}): ").strip() or current['email']
            team = input(f"Team ({current['team']}): ").strip() or current['team']
            role = input(f"Role ({current['role']}): ").strip() or current['role']
            
            # Update member
            mappings[github_alias] = {
                "email": email,
                "full_name": full_name,
                "team": team,
                "role": role
            }
            
            save_mappings(mappings)
            print(f"✅ Updated {full_name} ({github_alias})")
        else:
            print("❌ Invalid selection")
            
    except (ValueError, IndexError):
        print("❌ Invalid input")

def remove_team_member():
    """Interactive function to remove a team member."""
    mappings = load_mappings()
    
    if not mappings:
        print("❌ No team members found.")
        return
    
    print("\n🗑️  Remove Team Member")
    print("-" * 30)
    
    print("Current team members:")
    for i, alias in enumerate(sorted(mappings.keys()), 1):
        print(f"{i}. {alias} ({mappings[alias]['full_name']})")
    
    try:
        choice = int(input("\nSelect member number to remove: ")) - 1
        aliases = sorted(mappings.keys())
        
        if 0 <= choice < len(aliases):
            github_alias = aliases[choice]
            member_name = mappings[github_alias]['full_name']
            
            confirm = input(f"Remove {member_name} ({github_alias})? (y/N): ").strip().lower()
            if confirm == 'y':
                del mappings[github_alias]
                save_mappings(mappings)
                print(f"✅ Removed {member_name} ({github_alias})")
            else:
                print("❌ Cancelled")
        else:
            print("❌ Invalid selection")
            
    except (ValueError, IndexError):
        print("❌ Invalid input")

def import_from_csv():
    """Import team members from a CSV file."""
    import csv
    
    filename = input("CSV filename (format: github_alias,full_name,email,team,role): ").strip()
    
    if not os.path.exists(filename):
        print(f"❌ File not found: {filename}")
        return
    
    mappings = load_mappings()
    added_count = 0
    
    try:
        with open(filename, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                github_alias = row.get('github_alias', '').strip()
                if github_alias:
                    mappings[github_alias] = {
                        "email": row.get('email', f"{github_alias}@microsoft.com").strip(),
                        "full_name": row.get('full_name', github_alias).strip(),
                        "team": row.get('team', 'Azure SDK Java').strip(),
                        "role": row.get('role', 'Engineer').strip()
                    }
                    added_count += 1
        
        save_mappings(mappings)
        print(f"✅ Imported {added_count} team members from {filename}")
        
    except Exception as e:
        print(f"❌ Error importing CSV: {e}")

def main():
    """Main function for the alias mapping utility."""
    import sys
    
    print("🎯 GitHub Alias Mapping Manager")
    print("=" * 40)
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python alias_manager.py --list         # List all team members")
        print("  python alias_manager.py --add          # Add new team member")
        print("  python alias_manager.py --update       # Update existing member")
        print("  python alias_manager.py --remove       # Remove team member")
        print("  python alias_manager.py --import       # Import from CSV")
        return
    
    command = sys.argv[1].lower()
    
    if command == "--list":
        list_team_members()
    elif command == "--add":
        add_team_member()
    elif command == "--update":
        update_team_member()
    elif command == "--remove":
        remove_team_member()
    elif command == "--import":
        import_from_csv()
    else:
        print(f"❌ Unknown command: {command}")
        print("Use --list, --add, --update, --remove, or --import")

if __name__ == "__main__":
    main()
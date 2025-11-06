#!/usr/bin/env python3
"""
Update Assignee Formatting in EML Report Generator

This script updates all instances of GitHub username formatting to use proper email addresses
"""

import re

def update_assignee_formatting():
    """Update the EML report generator to use proper email formatting."""
    
    file_path = "sla_agent/reporting/eml_report_generator.py"
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace the old assignee formatting with the new method call
    old_pattern = r"assignee_list = ', '\.join\(\[f\"@\{a\}\" for a in alert\.assignees\]\) if alert\.assignees else \"Unassigned\""
    new_pattern = "assignee_list = self._format_assignees(alert.assignees)"
    
    # Count and perform replacements
    updated_content = re.sub(old_pattern, new_pattern, content)
    
    # Check if any replacements were made
    replacements_made = content != updated_content
    
    if replacements_made:
        # Write back the updated content
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        
        print("✅ Updated assignee formatting in EML report generator")
        
        # Count how many replacements were made
        count = len(re.findall(old_pattern, content))
        print(f"📊 Made {count} replacements")
    else:
        print("❌ No matching patterns found to replace")
        
        # Show what patterns exist
        existing_patterns = re.findall(r"assignee_list = .*", content)
        print(f"Found {len(existing_patterns)} existing assignee_list assignments:")
        for i, pattern in enumerate(existing_patterns):
            print(f"  {i+1}: {pattern}")

if __name__ == "__main__":
    update_assignee_formatting()
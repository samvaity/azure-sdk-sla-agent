"""
Business days calculation utilities for SLA metrics.

This module handles business day calculations, taking into account
weekends and holidays for accurate SLA deadline computations.
"""

from datetime import datetime, timedelta
from typing import List, Set
import holidays

from ..config.settings import Settings
from ..utils.logger import get_logger

logger = get_logger(__name__)


class BusinessDaysCalculator:
    """Calculate business days for SLA deadline computations."""
    
    def __init__(self, settings: Settings):
        """Initialize with settings for business days and holidays."""
        self.settings = settings
        self.business_days = set(settings.BUSINESS_DAYS)  # 0=Monday, 6=Sunday
        
        # Initialize holidays for the country
        try:
            self.holidays = holidays.country_holidays(settings.HOLIDAYS_COUNTRY)
        except Exception as e:
            logger.warning(f"Could not load holidays for {settings.HOLIDAYS_COUNTRY}: {e}")
            self.holidays = holidays.country_holidays("US")  # Fallback to US holidays
    
    def add_business_days(self, start_date: datetime, business_days: int) -> datetime:
        """
        Add a specified number of business days to a start date.
        
        Args:
            start_date: Starting datetime
            business_days: Number of business days to add
            
        Returns:
            Datetime after adding business days
        """
        if business_days == 0:
            return start_date
            
        current_date = start_date.date()
        days_added = 0
        
        while days_added < business_days:
            current_date += timedelta(days=1)
            
            # Check if it's a business day (not weekend or holiday)
            if self._is_business_day(current_date):
                days_added += 1
        
        # Preserve the time component from the original datetime
        return datetime.combine(current_date, start_date.time()).replace(
            tzinfo=start_date.tzinfo
        )
    
    def subtract_business_days(self, end_date: datetime, business_days: int) -> datetime:
        """
        Subtract a specified number of business days from an end date.
        
        Args:
            end_date: Ending datetime
            business_days: Number of business days to subtract
            
        Returns:
            Datetime after subtracting business days
        """
        if business_days == 0:
            return end_date
            
        current_date = end_date.date()
        days_subtracted = 0
        
        while days_subtracted < business_days:
            current_date -= timedelta(days=1)
            
            if self._is_business_day(current_date):
                days_subtracted += 1
        
        return datetime.combine(current_date, end_date.time()).replace(
            tzinfo=end_date.tzinfo
        )
    
    def count_business_days_between(self, start_date: datetime, end_date: datetime) -> int:
        """
        Count the number of business days between two dates.
        
        Args:
            start_date: Start datetime
            end_date: End datetime
            
        Returns:
            Number of business days between the dates
        """
        if start_date > end_date:
            return 0
            
        current_date = start_date.date()
        end_date_only = end_date.date()
        business_days_count = 0
        
        while current_date < end_date_only:
            current_date += timedelta(days=1)
            if self._is_business_day(current_date):
                business_days_count += 1
        
        return business_days_count
    
    def _is_business_day(self, date) -> bool:
        """
        Check if a given date is a business day.
        
        Args:
            date: Date to check (datetime.date object)
            
        Returns:
            True if it's a business day, False otherwise
        """
        # Check if it's a weekend
        if date.weekday() not in self.business_days:
            return False
        
        # Check if it's a holiday
        if date in self.holidays:
            return False
            
        return True
    
    def get_next_business_day(self, date: datetime) -> datetime:
        """Get the next business day after the given date."""
        next_day = date + timedelta(days=1)
        
        while not self._is_business_day(next_day.date()):
            next_day += timedelta(days=1)
            
        return next_day
    
    def get_previous_business_day(self, date: datetime) -> datetime:
        """Get the previous business day before the given date."""
        prev_day = date - timedelta(days=1)
        
        while not self._is_business_day(prev_day.date()):
            prev_day -= timedelta(days=1)
            
        return prev_day
    
    def is_business_day(self, date: datetime) -> bool:
        """Check if the given datetime falls on a business day."""
        return self._is_business_day(date.date())
    
    def get_business_days_in_month(self, year: int, month: int) -> List[datetime]:
        """
        Get all business days in a specific month.
        
        Args:
            year: Year
            month: Month (1-12)
            
        Returns:
            List of datetime objects for each business day in the month
        """
        from calendar import monthrange
        
        # Get the number of days in the month
        _, last_day = monthrange(year, month)
        
        business_days = []
        for day in range(1, last_day + 1):
            date = datetime(year, month, day)
            if self._is_business_day(date.date()):
                business_days.append(date)
        
        return business_days
    
    def get_upcoming_holidays(self, days_ahead: int = 30) -> List[tuple]:
        """
        Get upcoming holidays within a specified number of days.
        
        Args:
            days_ahead: Number of days to look ahead
            
        Returns:
            List of (date, holiday_name) tuples
        """
        today = datetime.now().date()
        end_date = today + timedelta(days=days_ahead)
        
        upcoming_holidays = []
        current_date = today
        
        while current_date <= end_date:
            if current_date in self.holidays:
                holiday_name = self.holidays[current_date]
                upcoming_holidays.append((current_date, holiday_name))
            current_date += timedelta(days=1)
        
        return upcoming_holidays
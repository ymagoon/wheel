"""Date utility functions."""

from datetime import date, datetime, time, timedelta
from typing import Optional, List
import calendar


# US Market holidays (approximate - doesn't include all observed days)
US_MARKET_HOLIDAYS_2024 = [
    date(2024, 1, 1),    # New Year's Day
    date(2024, 1, 15),   # MLK Day
    date(2024, 2, 19),   # Presidents Day
    date(2024, 3, 29),   # Good Friday
    date(2024, 5, 27),   # Memorial Day
    date(2024, 6, 19),   # Juneteenth
    date(2024, 7, 4),    # Independence Day
    date(2024, 9, 2),    # Labor Day
    date(2024, 11, 28),  # Thanksgiving
    date(2024, 12, 25),  # Christmas
]

US_MARKET_HOLIDAYS_2025 = [
    date(2025, 1, 1),    # New Year's Day
    date(2025, 1, 20),   # MLK Day
    date(2025, 2, 17),   # Presidents Day
    date(2025, 4, 18),   # Good Friday
    date(2025, 5, 26),   # Memorial Day
    date(2025, 6, 19),   # Juneteenth
    date(2025, 7, 4),    # Independence Day
    date(2025, 9, 1),    # Labor Day
    date(2025, 11, 27),  # Thanksgiving
    date(2025, 12, 25),  # Christmas
]

ALL_HOLIDAYS = set(US_MARKET_HOLIDAYS_2024 + US_MARKET_HOLIDAYS_2025)


def days_between(start_date: date, end_date: date) -> int:
    """
    Calculate calendar days between two dates.
    
    Args:
        start_date: Start date
        end_date: End date
        
    Returns:
        Number of days
    """
    return (end_date - start_date).days


def days_to_expiration(expiration_date: date, from_date: Optional[date] = None) -> int:
    """
    Calculate days to expiration.
    
    Args:
        expiration_date: Option expiration date
        from_date: Date to calculate from (defaults to today)
        
    Returns:
        Days to expiration (can be negative if expired)
    """
    if from_date is None:
        from_date = date.today()
    return (expiration_date - from_date).days


def is_market_day(check_date: date) -> bool:
    """
    Check if a date is a market trading day.
    
    Args:
        check_date: Date to check
        
    Returns:
        True if market is open on this day
    """
    # Weekend check
    if check_date.weekday() >= 5:
        return False
    
    # Holiday check
    if check_date in ALL_HOLIDAYS:
        return False
    
    return True


def get_market_days(start_date: date, end_date: date) -> int:
    """
    Calculate number of market trading days between two dates.
    
    Args:
        start_date: Start date
        end_date: End date
        
    Returns:
        Number of trading days
    """
    count = 0
    current = start_date
    
    while current <= end_date:
        if is_market_day(current):
            count += 1
        current += timedelta(days=1)
    
    return count


def is_market_open(check_time: Optional[datetime] = None) -> bool:
    """
    Check if the market is currently open.
    
    US market hours: 9:30 AM - 4:00 PM ET
    
    Args:
        check_time: Time to check (defaults to now)
        
    Returns:
        True if market is open
    """
    if check_time is None:
        check_time = datetime.now()
    
    # Check if it's a trading day
    if not is_market_day(check_time.date()):
        return False
    
    # Check market hours (simplified - assumes local time is ET)
    market_open = time(9, 30)
    market_close = time(16, 0)
    
    current_time = check_time.time()
    return market_open <= current_time <= market_close


def get_next_expiration_friday(from_date: Optional[date] = None) -> date:
    """
    Get the next Friday (typical weekly expiration day).
    
    Args:
        from_date: Date to search from (defaults to today)
        
    Returns:
        Next Friday date
    """
    if from_date is None:
        from_date = date.today()
    
    days_until_friday = (4 - from_date.weekday()) % 7
    if days_until_friday == 0:
        days_until_friday = 7
    
    return from_date + timedelta(days=days_until_friday)


def get_third_friday(year: int, month: int) -> date:
    """
    Get the third Friday of a month (monthly expiration day).
    
    Args:
        year: Year
        month: Month (1-12)
        
    Returns:
        Third Friday of the month
    """
    # Get first day of month
    first_day = date(year, month, 1)
    
    # Find first Friday
    days_until_friday = (4 - first_day.weekday()) % 7
    first_friday = first_day + timedelta(days=days_until_friday)
    
    # Third Friday is 14 days after first Friday
    return first_friday + timedelta(days=14)


def format_dte(dte: int) -> str:
    """
    Format DTE for display.
    
    Args:
        dte: Days to expiration
        
    Returns:
        Formatted string
    """
    if dte < 0:
        return f"{abs(dte)}d expired"
    elif dte == 0:
        return "Expires today"
    elif dte == 1:
        return "1 day"
    else:
        return f"{dte} days"
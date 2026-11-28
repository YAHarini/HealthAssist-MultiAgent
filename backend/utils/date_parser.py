from datetime import datetime, timedelta, date, time
import dateparser
import re


def parse_time(time_str: str) -> str:
    """Parse various time formats and return standardized format with AM/PM (e.g., '2:00 PM')"""
    time_str = time_str.strip().upper()
    
    try:
        # Try to parse with dateparser
        parsed = dateparser.parse(f"2000-01-01 {time_str}")
        
        if parsed:
            # Format as H:MM AM/PM (e.g., "2:00 PM", "10:30 AM")
            return parsed.strftime("%I:%M %p")
        
        # Fallback: try common patterns
        # Handle "14:00" (24-hour format)
        if re.match(r'^\d{1,2}:\d{2}$', time_str):
            hour, minute = map(int, time_str.split(':'))
            if 0 <= hour < 24:
                am_pm = "AM" if hour < 12 else "PM"
                display_hour = hour if hour <= 12 else hour - 12
                if display_hour == 0:
                    display_hour = 12
                return f"{display_hour}:{minute:02d} {am_pm}"
        
        # If parsing fails, return original
        return time_str
    
    except:
        return time_str


def parse_date(date_str: str) -> date:
    """Parse various date string formats into a date object, ensuring current year (2026)"""
    date_str = date_str.lower().strip()

    if date_str == "today":
        return datetime.today().date()

    if date_str == "tomorrow":
        return (datetime.today() + timedelta(days=1)).date()

    if date_str == "day after tomorrow":
        return (datetime.today() + timedelta(days=2)).date()

    today = datetime.today().date()
    current_year = today.year  # 2026
    
    # If the date string doesn't contain a year, append the current year BEFORE parsing
    # This ensures dateparser always uses the current year (2026) as default
    if not re.search(r'\b(20\d{2}|19\d{2})\b', date_str):
        # No year found in string, append current year
        date_str_with_year = f"{date_str} {current_year}"
    else:
        date_str_with_year = date_str
    
    # Parse with current year preference
    parsed = dateparser.parse(
        date_str_with_year,
        settings={'PREFER_DATES_FROM': 'future'}
    )

    if parsed:
        parsed_date = parsed.date()
        
        # If somehow still in past, move to next year
        if parsed_date < today:
            parsed_date = parsed_date.replace(year=parsed_date.year + 1)
        
        return parsed_date

    # Fallback - return today
    return today
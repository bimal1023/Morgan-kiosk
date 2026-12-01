"""
Opening hours rules (DR-F5: show when areas such as the Garden are closed).

Owner: Deewash

Times are stored as "HH:MM" strings (24-hour clock). Because they are
zero-padded, comparing the strings ("10:30" < "17:00") gives the same answer
as comparing the times.
"""

from datetime import date, timedelta

# Normal museum hours. Weekday: Monday = 0 ... Sunday = 6. Monday is closed.
MUSEUM_HOURS = {
    1: ("10:30", "17:00"),  # Tuesday
    2: ("10:30", "17:00"),  # Wednesday
    3: ("10:30", "17:00"),  # Thursday
    4: ("10:30", "20:00"),  # Friday
    5: ("10:30", "17:00"),  # Saturday
    6: ("10:30", "17:00"),  # Sunday
}

# Days with an early closing time: (month, day) -> closing time
EARLY_CLOSING = {(12, 24): "16:00", (12, 31): "17:00"}

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def thanksgiving(year):
    """Thanksgiving is the fourth Thursday of November."""
    first = date(year, 11, 1)
    days_until_thursday = (3 - first.weekday()) % 7  # Thursday = 3
    return first + timedelta(days=days_until_thursday + 21)


def holiday_closures(year):
    """Days the whole museum is closed: Thanksgiving, Christmas, New Year's Day."""
    return {thanksgiving(year), date(year, 12, 25), date(year, 1, 1)}


def hours_for(area_hours, day):
    """Return (open, close) for an area on a given date, or None if closed all day.

    area_hours = None means the area follows the normal museum hours.
    """
    if day in holiday_closures(day.year):
        return None
    table = area_hours if area_hours else MUSEUM_HOURS
    span = table.get(day.weekday())
    if span is None:
        return None
    open_time, close_time = span
    early = EARLY_CLOSING.get((day.month, day.day))
    if early and early < close_time:
        close_time = early
    return open_time, close_time


def is_area_open(area, now):
    """True if a visitor can enter this area at the date/time `now`.

    Areas without their own hours follow the museum's hours. The kiosks only
    run while the museum is open, so for those areas we always answer True.
    """
    if not area.get("hours"):
        return True
    span = hours_for(area["hours"], now.date())
    if span is None:
        return False
    current = now.strftime("%H:%M")
    return span[0] <= current < span[1]


def format_time(hhmm):
    """'11:00' -> '11 am', '10:30' -> '10:30 am', '20:00' -> '8 pm'."""
    hour, minute = (int(part) for part in hhmm.split(":"))
    suffix = "am" if hour < 12 else "pm"
    hour12 = hour % 12 or 12
    return "%d %s" % (hour12, suffix) if minute == 0 else "%d:%02d %s" % (hour12, minute, suffix)


def next_opening_text(area, now):
    """Sentence telling the visitor when a closed area opens next."""
    for days_ahead in range(0, 15):
        day = now.date() + timedelta(days=days_ahead)
        span = hours_for(area.get("hours"), day)
        if span is None:
            continue
        if days_ahead == 0 and now.strftime("%H:%M") >= span[0]:
            continue  # today's opening time has already passed
        if days_ahead == 0:
            label = "today"
        elif days_ahead == 1:
            label = "tomorrow"
        else:
            label = "on " + DAY_NAMES[day.weekday()]
        return "It opens %s at %s." % (label, format_time(span[0]))
    return "Please ask a member of staff for opening times."


def hours_today_text(area, now):
    """Short label for the floor plan, e.g. 'Open today 11 am - 8 pm'."""
    span = hours_for(area.get("hours"), now.date())
    if span is None:
        return "Closed today"
    return "Open today %s - %s" % (format_time(span[0]), format_time(span[1]))

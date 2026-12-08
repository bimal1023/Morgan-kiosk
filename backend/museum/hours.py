"""Opening hours. Times are zero-padded "HH:MM" strings, so string comparison works."""

from datetime import date, timedelta

# Weekday: Monday = 0 (closed) ... Sunday = 6.
MUSEUM_HOURS = {
    1: ("10:30", "17:00"),
    2: ("10:30", "17:00"),
    3: ("10:30", "17:00"),
    4: ("10:30", "20:00"),
    5: ("10:30", "17:00"),
    6: ("10:30", "17:00"),
}

EARLY_CLOSING = {(12, 24): "16:00", (12, 31): "17:00"}

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def thanksgiving(year):
    first = date(year, 11, 1)
    days_until_thursday = (3 - first.weekday()) % 7
    return first + timedelta(days=days_until_thursday + 21)


def holiday_closures(year):
    return {thanksgiving(year), date(year, 12, 25), date(year, 1, 1)}


def hours_for(area_hours, day):
    """(open, close) on that date, or None if closed. area_hours=None means museum hours."""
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
    # Kiosks only run while the museum is open, so areas on museum hours are always open.
    if not area.get("hours"):
        return True
    span = hours_for(area["hours"], now.date())
    if span is None:
        return False
    current = now.strftime("%H:%M")
    return span[0] <= current < span[1]


def format_time(hhmm):
    hour, minute = (int(part) for part in hhmm.split(":"))
    suffix = "am" if hour < 12 else "pm"
    hour12 = hour % 12 or 12
    return "%d %s" % (hour12, suffix) if minute == 0 else "%d:%02d %s" % (hour12, minute, suffix)


def next_opening_text(area, now):
    for days_ahead in range(0, 15):
        day = now.date() + timedelta(days=days_ahead)
        span = hours_for(area.get("hours"), day)
        if span is None:
            continue
        if days_ahead == 0 and now.strftime("%H:%M") >= span[0]:
            continue
        if days_ahead == 0:
            label = "today"
        elif days_ahead == 1:
            label = "tomorrow"
        else:
            label = "on " + DAY_NAMES[day.weekday()]
        return "It opens %s at %s." % (label, format_time(span[0]))
    return "Please ask a member of staff for opening times."


def hours_today_text(area, now):
    span = hours_for(area.get("hours"), now.date())
    if span is None:
        return "Closed today"
    return "Open today %s - %s" % (format_time(span[0]), format_time(span[1]))

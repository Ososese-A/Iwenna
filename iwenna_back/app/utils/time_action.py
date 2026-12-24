from datetime import datetime, timedelta, timezone

UNIT_DAYS = {"day": 1, "week": 7, "month": 30, "year": 365}


def utcnow():
    return datetime.now(timezone.utc)


def parse_date(value, *formats):
    for pattern in formats or ("%Y-%m-%d",):
        try:
            return datetime.strptime(str(value).strip(), pattern).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def end_of_day(value):
    return value + timedelta(hours=23, minutes=59) if value else None


def add_duration(start, count, unit):
    days = UNIT_DAYS.get(unit.lower().rstrip("s"))
    if not start or not days:
        return None
    try:
        return start + timedelta(days=round(float(count) * days))
    except (OverflowError, ValueError):
        return None


def long_date(value):
    return f"{value.day} {value:%B %Y}" if value else ""

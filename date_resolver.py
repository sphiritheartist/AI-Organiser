"""Resolve supported English date phrases against a local reference date."""
import re
from datetime import date, timedelta

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = ["january", "february", "march", "april", "may", "june",
          "july", "august", "september", "october", "november", "december"]
NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}


def resolve_due_date(phrase: str | None, today: date | None = None) -> date | None:
    if not phrase:
        return None
    today = today or date.today()
    phrase = " ".join(phrase.lower().strip().split())
    if phrase in {"today", "tomorrow", "yesterday"}:
        return today + timedelta(days={"today": 0, "tomorrow": 1, "yesterday": -1}[phrase])
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", phrase):
        try:
            return date.fromisoformat(phrase)
        except ValueError:
            return None
    relative = re.fullmatch(r"in (\d+|one|two|three|four|five|six|seven) (day|week)s?", phrase)
    if relative:
        number = relative[1]
        amount = int(number) if number.isdigit() else NUMBERS[number]
        if amount > 365:
            return None
        return today + timedelta(days=amount * (7 if relative[2] == "week" else 1))
    weekday = re.fullmatch(r"(?:(this|next) )?(" + "|".join(WEEKDAYS) + r")", phrase)
    if weekday:
        modifier, name = weekday.groups()
        target = WEEKDAYS.index(name)
        if modifier == "next":
            return today + timedelta(days=7 - today.weekday() + target)
        if modifier == "this":
            return today + timedelta(days=target - today.weekday()) if target >= today.weekday() else None
        return today + timedelta(days=(target - today.weekday()) % 7)
    month_pattern = "|".join(MONTHS)
    month_first = re.fullmatch(rf"({month_pattern}) (\d{{1,2}}),? (\d{{4}})", phrase)
    day_first = re.fullmatch(rf"(\d{{1,2}}) ({month_pattern}) (\d{{4}})", phrase)
    if month_first or day_first:
        if month_first:
            month, day, year = month_first.groups()
        else:
            day, month, year = day_first.groups()
        try:
            return date(int(year), MONTHS.index(month) + 1, int(day))
        except ValueError:
            return None
    return None

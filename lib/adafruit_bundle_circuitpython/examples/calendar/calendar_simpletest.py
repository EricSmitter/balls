# SPDX-FileCopyrightText: Copyright (c) 2026 Tim Cocks for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""Print a month and a few facts about it. Works the same with CPython's ``calendar``:
change the import to ``import calendar``."""

import adafruit_calendar as calendar

YEAR, MONTH = 2027, 3

# Sunday as the first column, as on US wall calendars
calendar.setfirstweekday(calendar.SUNDAY)
calendar.prmonth(YEAR, MONTH)
print()

first_weekday, ndays = calendar.monthrange(YEAR, MONTH)
print(f"{calendar.month_name[MONTH]} {YEAR} starts on a {calendar.day_name[first_weekday]}")
print(f"and has {ndays} days. {YEAR} is a leap year: {calendar.isleap(YEAR)}")

# The grid as numbers, e.g. to draw on a display (0 = a day of another month)
for week in calendar.monthcalendar(YEAR, MONTH):
    print(week)

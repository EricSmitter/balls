# SPDX-FileCopyrightText: Copyright (c) 2026 Tim Cocks for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""Serve month and year calendars as web pages with ``adafruit_httpserver``.

Needs a board with native Wi-Fi (``wifi`` module) set up through ``CIRCUITPY_WIFI_SSID`` and
``CIRCUITPY_WIFI_PASSWORD`` in settings.toml, plus ``adafruit_httpserver`` and
``adafruit_connection_manager`` in /lib. Then browse to the address it prints:

* ``/``: this month, with today marked
* ``/2027/3``: March 2027
* ``/2027``: all of 2027

"Today" comes from the board's clock (``time.localtime()``); set it with ``adafruit_ntp`` or
``rtc`` first if your board has no battery-backed clock.
"""

import time

import wifi
from adafruit_connection_manager import get_radio_socketpool
from adafruit_httpserver import NOT_FOUND_404, Request, Response, Server

import adafruit_calendar as calendar

STYLE = """<style>
body { font-family: sans-serif; }
table.month { border-collapse: collapse; margin: 0.5em; }
table.month td, table.month th { border: 1px solid #ccc; padding: 0.3em 0.5em; text-align: right; }
th.month { background: #335; color: white; text-align: center; }
td.sat, td.sun { background: #eef; }
td.noday { border: none; }
td.today { background: #fc6; font-weight: bold; }
table.year > tbody > tr > td { vertical-align: top; }
</style>"""


class MarkedCalendar(calendar.HTMLCalendar):
    """An HTMLCalendar that adds the CSS class "today" to one day of one month."""

    def __init__(self, today, firstweekday=calendar.SUNDAY):
        super().__init__(firstweekday)
        self.today = today  # (year, month, day)
        self.shown = None  # (year, month) being formatted

    def formatday(self, day, weekday):
        if day and self.shown + (day,) == self.today:
            return f'<td class="{self.cssclasses[weekday]} today">{day}</td>'
        return super().formatday(day, weekday)

    def formatmonth(self, theyear, themonth, withyear=True):
        self.shown = (theyear, themonth)
        return super().formatmonth(theyear, themonth, withyear)


def today():
    now = time.localtime()
    return now.tm_year, now.tm_mon, now.tm_mday


def page(title, body):
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{title}</title>{STYLE}</head><body>{body}</body></html>"
    )


def month_page(year, month):
    table = MarkedCalendar(today()).formatmonth(year, month)  # IllegalMonthError if not 1-12
    prev_y, prev_m = (year - 1, 12) if month == 1 else (year, month - 1)
    next_y, next_m = (year + 1, 1) if month == 12 else (year, month + 1)
    links = (
        f"<p><a href='/{prev_y}/{prev_m}'>&larr; {calendar.month_abbr[prev_m]}</a> | "
        f"<a href='/{year}'>{year}</a> | "
        f"<a href='/{next_y}/{next_m}'>{calendar.month_abbr[next_m]} &rarr;</a></p>"
    )
    return page(f"{calendar.month_name[month]} {year}", table + links)


def year_page(year):
    cal = MarkedCalendar(today())
    links = (
        f"<p><a href='/{year - 1}'>&larr; {year - 1}</a> | "
        f"<a href='/{year + 1}'>{year + 1} &rarr;</a></p>"
    )
    return page(str(year), cal.formatyear(year, 4) + links)


pool = get_radio_socketpool(wifi.radio)
server = Server(pool, debug=True)


@server.route("/")
def this_month(request: Request):
    year, month, _ = today()
    return Response(request, month_page(year, month), content_type="text/html")


@server.route("/<year>/<month>")
def one_month(request: Request, year: str, month: str):
    try:
        body = month_page(int(year), int(month))
    except ValueError:  # not a number, or calendar.IllegalMonthError
        return Response(request, "No such month", status=NOT_FOUND_404)
    return Response(request, body, content_type="text/html")


@server.route("/<year>")
def one_year(request: Request, year: str):
    try:
        body = year_page(int(year))
    except ValueError:
        return Response(request, "No such year", status=NOT_FOUND_404)
    return Response(request, body, content_type="text/html")


server.serve_forever(str(wifi.radio.ipv4_address))

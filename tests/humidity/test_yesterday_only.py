"""Humidity group — only yesterday's statistics count, in local time.

The statistics may reach beyond yesterday, e.g. when the action is called
without `end_time`. Rows are assigned to a day by their local start time:
in CET, yesterday (16 December) runs from 15 Dec 23:00 UTC to 16 Dec 23:00 UTC.
"""
from datetime import timedelta, timezone

from tests.humidity.helpers import YESTERDAY, hourly, render_rooms

CET = timezone(timedelta(hours=1))
TODAY = YESTERDAY + timedelta(days=1)
DAY_BEFORE = YESTERDAY - timedelta(days=1)


def test_todays_rows_are_ignored(render):
    """The night was dry after airing at 01:00, but that is today."""
    rows = hourly(75) + hourly([75] + [55] * 5, day=TODAY)
    result = render_rooms(render, {"Küche": {"sensor.kueche_humidity": rows}})
    assert result == 'Gestern war der Raum "Küche" zu feucht.'


def test_rows_from_the_day_before_are_ignored(render):
    rows = hourly(55, day=DAY_BEFORE) + hourly(75)
    result = render_rooms(render, {"Küche": {"sensor.kueche_humidity": rows}})
    assert result == 'Gestern war der Raum "Küche" zu feucht.'


def test_no_rows_for_yesterday_is_not_reported(render):
    """Humid the day before, but the sensor reported nothing yesterday."""
    rows = hourly(75, day=DAY_BEFORE)
    result = render_rooms(render, {"Küche": {"sensor.kueche_humidity": rows}})
    assert result == ""


def test_days_follow_the_local_time_zone(render):
    """In UTC, the dry 23:00 hour would belong to yesterday; in CET it is today."""
    local_midnight = hourly(75, day=DAY_BEFORE)[-1]   # 15 Dec 23:00 UTC = 16 Dec 00:00 CET
    rows = [local_midnight] + hourly([75] * 23 + [55])  # 16 Dec 23:00 UTC = 17 Dec 00:00 CET
    result = render_rooms(render, {"Küche": {"sensor.kueche_humidity": rows}}, local_tz=CET)
    assert result == 'Gestern war der Raum "Küche" zu feucht.'

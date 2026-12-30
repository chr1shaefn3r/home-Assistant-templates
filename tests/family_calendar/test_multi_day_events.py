"""Calendar group — events spanning several days (e.g. vacation blockers).

A multi-day event is only mentioned on its first two days. From the third
day on it is left out; if nothing else is planned, the "no events" sentence
is shown instead.

Test vacation: all-day Mon 2026-03-23 … Sun 2026-03-29
(HA reports all-day events with an exclusive end date: 2026-03-30).
"""
from datetime import datetime

import pytest

TEMPLATE = "family_calendar/daily_family_summary.jinja"

VACATION = {"start": "2026-03-23", "end": "2026-03-30", "summary": "Urlaub"}

DENTIST = {
    "start": "2026-03-25T09:00:00+01:00",
    "end": "2026-03-25T09:30:00+01:00",
    "summary": "Zahnarzt",
}

# Timed multi-day event: Mon 14:00 until Fri 10:00.
CONFERENCE = {
    "start": "2026-03-23T14:00:00+01:00",
    "end": "2026-03-27T10:00:00+01:00",
    "summary": "Konferenz",
}

NO_EVENTS = "Es sind keine Familientermine für den Rest des Tages geplant."


def on(day: int) -> datetime:
    return datetime(2026, 3, day, 6, 0, 0)


@pytest.mark.parametrize("day", [23, 24], ids=["first day", "second day"])
def test_multi_day_event_mentioned_on_first_two_days(render, day):
    result = render(TEMPLATE, now=on(day), variables={"events": [VACATION]})
    assert result == "Folgende Familientermine sind für heute noch geplant:\nUrlaub, Ganztagestermin"


@pytest.mark.parametrize("day", [25, 26, 29], ids=["third day", "fourth day", "last day"])
def test_multi_day_event_not_mentioned_from_third_day(render, day):
    result = render(TEMPLATE, now=on(day), variables={"events": [VACATION]})
    assert result == NO_EVENTS


def test_other_events_still_listed_on_third_day(render):
    result = render(TEMPLATE, now=on(25), variables={"events": [VACATION, DENTIST]})
    assert result == "Folgende Familientermine sind für heute noch geplant:\nZahnarzt von 9 Uhr bis 9 Uhr 30"


def test_timed_multi_day_event_not_mentioned_from_third_day(render):
    result = render(TEMPLATE, now=on(25), variables={"events": [CONFERENCE]})
    assert result == NO_EVENTS

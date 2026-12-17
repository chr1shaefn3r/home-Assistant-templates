"""Shared helpers for the humidity tests: sensors, rooms and recorder statistics."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

from tests.conftest import _State

TEMPLATE = "humidity/humid_rooms_summary.jinja"

# The template runs in the morning summary and looks back at yesterday.
NOW = datetime(2026, 12, 17, 6, 0, 0)
YESTERDAY = date(2026, 12, 16)


def hourly(means, day: date = YESTERDAY) -> list[dict]:
    """Rows of a `recorder.get_statistics` response (period: hour, types: [mean]).

    `means` is either one value for all 24 hours of `day`, or a list with one
    value per hour. Like Home Assistant, `start` and `end` are UTC ISO strings.
    """
    if not isinstance(means, list):
        means = [means] * 24
    midnight = datetime.combine(day, time(), tzinfo=timezone.utc)
    return [
        {
            "start": (midnight + timedelta(hours=hour)).isoformat(),
            "end": (midnight + timedelta(hours=hour + 1)).isoformat(),
            "mean": mean,
        }
        for hour, mean in enumerate(means)
    ]


def humidity_sensor(entity_id: str) -> _State:
    return _State(entity_id, "50", {"device_class": "humidity", "unit_of_measurement": "%"})


def render_rooms(render, rooms: dict[str, dict[str, list[dict]]], **kwargs) -> str:
    """Render the template for `rooms`: {area name: {sensor entity_id: statistics rows}}.

    Every sensor is a humidity sensor assigned to its area; its rows are passed
    to the template as `humidity_statistics`.
    """
    sensors, areas, statistics = [], {}, {}
    for area, room_sensors in rooms.items():
        for entity_id, rows in room_sensors.items():
            sensors.append(humidity_sensor(entity_id))
            areas[entity_id] = area
            statistics[entity_id] = rows
    variables = {"humidity_statistics": statistics, **kwargs.pop("variables", {})}
    return render(
        TEMPLATE,
        now=kwargs.pop("now", NOW),
        state_objects=sensors,
        areas=areas,
        variables=variables,
        **kwargs,
    )

"""Humidity group — a room only counts if it stayed above 70 % for the whole day.

Mould needs sustained humidity: one dry hour (e.g. after airing the room) is
enough for the room not to be reported. The threshold itself is not "above".
"""
from tests.humidity.helpers import hourly, render_rooms

# Humid all day except 08:00–09:00, when the room was aired.
AIRED_ONCE = [80] * 8 + [62] + [80] * 15


def test_one_dry_hour_is_not_reported(render):
    result = render_rooms(render, {"Küche": {"sensor.kueche_humidity": hourly(AIRED_ONCE)}})
    assert result == ""


def test_exactly_at_threshold_is_not_reported(render):
    result = render_rooms(render, {"Küche": {"sensor.kueche_humidity": hourly([71] * 23 + [70])}})
    assert result == ""


def test_just_above_threshold_all_day_is_reported(render):
    result = render_rooms(render, {"Küche": {"sensor.kueche_humidity": hourly(70.1)}})
    assert result == 'Gestern war der Raum "Küche" zu feucht.'

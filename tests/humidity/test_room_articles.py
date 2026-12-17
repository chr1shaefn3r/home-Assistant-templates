"""Humidity group — a single room is named with its German article.

Area names carry no grammatical gender, so the template derives the article
from how the area name's first word ends ("Waschküche" → die, "Badezimmer"
→ das, "Hauswirtschaftsraum" → der). Words after the first, such as "oben",
are left alone. An unknown name falls back to "der Raum" with the name quoted,
which is always correct German.
"""
import pytest

from tests.humidity.helpers import hourly, render_rooms


@pytest.mark.parametrize(("room", "expected"), [
    ("Küche",               "Gestern war die Küche zu feucht."),
    ("Waschküche",          "Gestern war die Waschküche zu feucht."),
    ("Speisekammer",        "Gestern war die Speisekammer zu feucht."),
    ("Bad oben",            "Gestern war das Bad oben zu feucht."),
    ("Badezimmer",          "Gestern war das Badezimmer zu feucht."),
    ("Kinderzimmer Lisa",   "Gestern war das Kinderzimmer Lisa zu feucht."),
    ("Gäste-WC",            "Gestern war das Gäste-WC zu feucht."),
    ("Keller",              "Gestern war der Keller zu feucht."),
    ("Hauswirtschaftsraum", "Gestern war der Hauswirtschaftsraum zu feucht."),
    ("Flur unten",          "Gestern war der Flur unten zu feucht."),
])
def test_known_room_gets_its_article(render, room, expected):
    assert render_rooms(render, {room: {"sensor.room_humidity": hourly(75)}}) == expected


@pytest.mark.parametrize("room", ["Lisas Reich", "OG Bad"])
def test_unknown_room_falls_back_to_der_raum(render, room):
    result = render_rooms(render, {room: {"sensor.room_humidity": hourly(75)}})
    assert result == f'Gestern war der Raum "{room}" zu feucht.'

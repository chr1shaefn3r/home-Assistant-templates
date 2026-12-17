"""Humidity group — one room was too humid all of yesterday."""
from tests.humidity.helpers import hourly, render_rooms


def test_one_humid_room(render):
    result = render_rooms(render, {
        "Küche":    {"sensor.kueche_humidity": hourly(75)},
        "Bad oben": {"sensor.bad_oben_humidity": hourly(60)},
    })
    assert result == 'Gestern war der Raum "Küche" zu feucht.'

"""Humidity group — `humidity_threshold` replaces the default of 70 %."""
from tests.humidity.helpers import hourly, render_rooms

KUECHE_65 = {"Küche": {"sensor.kueche_humidity": hourly(65)}}
KUECHE_75 = {"Küche": {"sensor.kueche_humidity": hourly(75)}}


def test_lower_threshold_reports_more(render):
    result = render_rooms(render, KUECHE_65, variables={"humidity_threshold": 60})
    assert result == 'Gestern war der Raum "Küche" zu feucht.'


def test_higher_threshold_reports_less(render):
    result = render_rooms(render, KUECHE_75, variables={"humidity_threshold": 80})
    assert result == ""

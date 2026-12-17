"""Humidity group — several rooms were too humid yesterday.

The rooms are listed most humid first, ranked by their average humidity
over the day, so the room that needs attention most comes first.
"""
from tests.humidity.helpers import hourly, render_rooms


def test_two_humid_rooms(render):
    result = render_rooms(render, {
        "Bad oben":   {"sensor.bad_oben_humidity": hourly(74)},
        "Küche":      {"sensor.kueche_humidity": hourly(82)},
        "Wohnzimmer": {"sensor.wohnzimmer_humidity": hourly(55)},
    })
    assert result == 'Zu feuchte Räume gestern: "Küche", "Bad oben"'


def test_ranked_by_average_not_peak(render):
    """The Küche peaks at 95 % while cooking, but the Keller is damper on average."""
    result = render_rooms(render, {
        "Bad oben": {"sensor.bad_oben_humidity": hourly(71)},
        "Küche":    {"sensor.kueche_humidity": hourly([72] * 20 + [95] * 4)},
        "Keller":   {"sensor.keller_humidity": hourly(78)},
    })
    assert result == 'Zu feuchte Räume gestern: "Keller", "Küche", "Bad oben"'

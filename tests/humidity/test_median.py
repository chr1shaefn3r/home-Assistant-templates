"""Humidity group — a room with several sensors goes by their median.

Every hour, the median of the room's sensors is taken (the middle value, or
the mean of the two middle values for an even count). The room counts as too
humid when that median stayed above 70 % for every hour of yesterday. One
outlier, such as a sensor next to the shower, cannot decide on its own.
"""
from tests.humidity.helpers import hourly, render_rooms


def test_two_of_three_sensors_humid_is_reported(render):
    result = render_rooms(render, {"Küche": {
        "sensor.kueche_fenster_humidity": hourly(80),
        "sensor.kueche_herd_humidity":    hourly(76),
        "sensor.kueche_tuer_humidity":    hourly(60),
    }})
    assert result == 'Gestern war der Raum "Küche" zu feucht.'


def test_one_of_three_sensors_humid_is_not_reported(render):
    result = render_rooms(render, {"Küche": {
        "sensor.kueche_fenster_humidity": hourly(85),
        "sensor.kueche_herd_humidity":    hourly(60),
        "sensor.kueche_tuer_humidity":    hourly(65),
    }})
    assert result == ""


def test_two_sensors_use_the_mean_of_both(render):
    """80 % and 62 % → median 71 % → too humid."""
    result = render_rooms(render, {"Küche": {
        "sensor.kueche_fenster_humidity": hourly(80),
        "sensor.kueche_tuer_humidity":    hourly(62),
    }})
    assert result == 'Gestern war der Raum "Küche" zu feucht.'


def test_two_sensors_with_median_below_threshold_not_reported(render):
    """80 % and 58 % → median 69 % → fine."""
    result = render_rooms(render, {"Küche": {
        "sensor.kueche_fenster_humidity": hourly(80),
        "sensor.kueche_tuer_humidity":    hourly(58),
    }})
    assert result == ""


def test_median_is_taken_hour_by_hour(render):
    """Each sensor dips to 60 % for half a day, but never two at the same time:
    the hourly median stays at 75 % all day."""
    result = render_rooms(render, {"Küche": {
        "sensor.kueche_fenster_humidity": hourly([80] * 12 + [60] * 12),
        "sensor.kueche_herd_humidity":    hourly([60] * 12 + [80] * 12),
        "sensor.kueche_tuer_humidity":    hourly(75),
    }})
    assert result == 'Gestern war der Raum "Küche" zu feucht.'


def test_rooms_ranked_by_average_median(render):
    """Bad oben has the dampest single sensor, but the Küche's median is higher."""
    result = render_rooms(render, {
        "Bad oben": {
            "sensor.bad_oben_dusche_humidity":  hourly(95),
            "sensor.bad_oben_fenster_humidity": hourly(72),
            "sensor.bad_oben_tuer_humidity":    hourly(72),
        },
        "Küche": {
            "sensor.kueche_fenster_humidity": hourly(80),
            "sensor.kueche_herd_humidity":    hourly(78),
        },
    })
    assert result == 'Zu feuchte Räume gestern: "Küche", "Bad oben"'

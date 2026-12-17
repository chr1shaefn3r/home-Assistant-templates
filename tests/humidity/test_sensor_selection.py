"""Humidity group — which sensors count for a room.

A room is a Home Assistant area. Counted are sensors with
`device_class: humidity` that are assigned to an area (directly or through
their device) and are not labelled `outdoor`: outside air is often above
70 % all day in winter, which says nothing about mould indoors.
"""
from tests.conftest import _State
from tests.humidity.helpers import NOW, TEMPLATE, hourly, humidity_sensor

KUECHE = humidity_sensor("sensor.kueche_humidity")
UNASSIGNED = humidity_sensor("sensor.spare_humidity")
GARTEN = humidity_sensor("sensor.garten_humidity")
KUECHE_TEMPERATURE = _State("sensor.kueche_temperature", "21", {"device_class": "temperature"})


def render_sensors(render, sensors, areas, statistics, labels=None):
    return render(
        TEMPLATE,
        now=NOW,
        state_objects=sensors,
        areas=areas,
        labels=labels,
        variables={"humidity_statistics": statistics},
    )


def test_sensor_without_area_is_ignored(render):
    result = render_sensors(
        render,
        [KUECHE, UNASSIGNED],
        areas={"sensor.kueche_humidity": "Küche"},
        statistics={
            "sensor.kueche_humidity": hourly(75),
            "sensor.spare_humidity": hourly(90),
        },
    )
    assert result == 'Gestern war der Raum "Küche" zu feucht.'


def test_outdoor_sensor_is_ignored(render):
    result = render_sensors(
        render,
        [KUECHE, GARTEN],
        areas={"sensor.kueche_humidity": "Küche", "sensor.garten_humidity": "Garten"},
        statistics={
            "sensor.kueche_humidity": hourly(60),
            "sensor.garten_humidity": hourly(92),
        },
        labels={"outdoor": ["sensor.garten_humidity"]},
    )
    assert result == ""


def test_other_sensors_in_the_statistics_are_ignored(render):
    """The statistics may hold other sensors too, e.g. for another template."""
    result = render_sensors(
        render,
        [KUECHE, KUECHE_TEMPERATURE],
        areas={"sensor.kueche_humidity": "Küche", "sensor.kueche_temperature": "Küche"},
        statistics={
            "sensor.kueche_humidity": hourly(60),
            "sensor.kueche_temperature": hourly(75),
        },
    )
    assert result == ""


def test_sensor_without_statistics_is_ignored(render):
    """A sensor without long-term statistics (no state_class) does not count."""
    second = humidity_sensor("sensor.kueche_fenster_humidity")
    result = render_sensors(
        render,
        [KUECHE, second],
        areas={"sensor.kueche_humidity": "Küche", "sensor.kueche_fenster_humidity": "Küche"},
        statistics={"sensor.kueche_humidity": hourly(75)},
    )
    assert result == 'Gestern war der Raum "Küche" zu feucht.'

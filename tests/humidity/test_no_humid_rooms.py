"""Humidity group — renders nothing when no room was too humid yesterday."""
from tests.humidity.helpers import NOW, TEMPLATE, hourly, render_rooms


def test_rooms_below_threshold_render_nothing(render):
    result = render_rooms(render, {
        "Küche":    {"sensor.kueche_humidity": hourly(55)},
        "Bad oben": {"sensor.bad_oben_humidity": hourly(65)},
    })
    assert result == ""


def test_without_statistics_renders_nothing(render):
    """No `humidity_statistics` passed, e.g. the statistics action was not called."""
    assert render(TEMPLATE, now=NOW) == ""

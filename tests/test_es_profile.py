"""tests for es_profile.py, the waveguide's curve. Run: python -m pytest tests -q

Expected values are worked out by hand from the formula (see es_profile.py), not taken from the module."""
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import es_profile as es  # noqa: E402


def test_starts_on_cone_line():
    # the cone's line through its edge (55, -5) at slope 0.38, at r 75: -5 + 0.38 * 20
    assert es.height(75.0) == pytest.approx(2.60, abs=1e-6)


def test_start_slope_is_cone_slope():
    assert es.slope(75.0 + 1e-6) == pytest.approx(0.38, abs=1e-4)


def test_lands_flat_at_petal_tips():
    # p = 1.45: the slope falls as (1 - u)^0.45, so it is checked very close to the end
    assert abs(es.slope(240.0 - 1e-6)) < 1e-3
    assert es.slope(240.0) == pytest.approx(0.0, abs=1e-12)
    assert es.height(250.0) == es.height(240.0)
    assert es.slope(250.0) == 0.0


def test_reference_heights():
    # D = 0.38 * 165 / 1.7; heights worked out by hand: 9.815, 13.78, 28.13, 39.48
    assert es.fit()['D'] == pytest.approx(36.88, abs=0.05)
    assert es.height(95.0) == pytest.approx(9.8, abs=0.05)
    assert es.height(107.0) == pytest.approx(13.8, abs=0.05)
    assert es.height(160.0) == pytest.approx(28.1, abs=0.05)
    assert es.height(240.0) == pytest.approx(39.5, abs=0.05)


def test_surface_y_is_measured_from_the_driver_front():
    assert es.surface_y(240.0) == pytest.approx(es.DRIVER_FRONT_Y - 39.48, abs=0.01)


def test_driver_front_unchanged():
    # the seat does not move: today's curve (D 60, from r 93.5 over 130) followed in to r 88
    today = -187 + 60 * (1 + 5.5 / 130) ** 1.45 * math.exp(0.25 * 5.5 / 130)
    assert es.DRIVER_FRONT_Y == pytest.approx(today, abs=1e-9)


def test_pocket_cover():
    # thinnest over the pocket's inner edge, r 78.15: height 3.787, less 2.5, times cos(atan(0.3739))
    assert es.pocket_cover() >= es.COVER_MIN
    assert es.pocket_cover() == pytest.approx(1.206, abs=0.005)


@pytest.mark.parametrize('r_s', (73.0, 75.0, 78.0))
@pytest.mark.parametrize('s_c', (0.33, 0.38, 0.43))
def test_fit_holds_for_measured_ranges(monkeypatch, r_s, s_c):
    monkeypatch.setattr(es, 'R_S', r_s)
    monkeypatch.setattr(es, 'CONE_SLOPE', s_c)
    f = es.fit()
    assert f['L'] == pytest.approx(240.0 - r_s)
    assert es.height(r_s) == pytest.approx(-5.0 + s_c * (r_s - 55.0), abs=1e-9)
    assert es.slope(r_s + 1e-6) == pytest.approx(s_c, abs=1e-4)
    assert abs(es.slope(240.0 - 1e-6)) < 1e-3

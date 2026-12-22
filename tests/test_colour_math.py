import json

import pytest

import colour_math as cm


def test_srgb_known_values():
    assert cm.srgb_to_linear(0.5) == pytest.approx(0.214041, abs=1e-6)
    assert cm.srgb_to_linear(0.04045) == pytest.approx(0.04045 / 12.92)
    assert cm.hex_to_linear("#808080")[0] == pytest.approx(0.215861, abs=1e-6)


@pytest.mark.parametrize("value", [0.0, 0.001, 0.0031308, 0.18, 0.5, 1.0])
def test_srgb_round_trip(value):
    assert cm.srgb_to_linear(cm.linear_to_srgb(value)) == pytest.approx(value, abs=1e-6)


def test_fresnel_known_values():
    assert cm.f0_from_ior(1.5) == pytest.approx(0.04)
    assert cm.fresnel_dielectric(1.0, 1.5) == pytest.approx(0.04)
    assert cm.fresnel_dielectric(0.0, 1.5) == pytest.approx(1.0)
    assert cm.schlick(1.0, 0.04) == pytest.approx(0.04)
    assert cm.schlick(0.0, 0.04) == pytest.approx(1.0)


def test_schlick_stays_close_to_exact_for_glass():
    worst = max(abs(cm.schlick(i / 100, 0.04) - cm.fresnel_dielectric(i / 100, 1.5)) for i in range(101))
    assert worst < 0.04


def test_cli(capsys):
    assert cm.main(["f0", "1.33"]) == 0
    assert json.loads(capsys.readouterr().out)["f0"] == pytest.approx(0.020059, abs=1e-6)
    assert cm.main(["hex", "nope"]) == 2

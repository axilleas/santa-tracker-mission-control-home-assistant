import pytest

from custom_components.santa_mission_control.telemetry import TARGETS, calculate


@pytest.mark.parametrize(
    "phase,seconds,speed,percent",
    [
        ("pre_flight", 100, 1, 0),
        ("at_stop", 750, 60, 50),
        ("flying", 45000, 1, 50),
        ("flying", 91000, 1, 99.9),
        ("landed", 1, 1, 100),
    ],
)
def test_progress(phase, seconds, speed, percent):
    data = calculate(phase, seconds, speed)
    assert data["progress"] == percent
    assert (data["speed"] > 0) == (phase == "flying")
    assert (data["altitude"] > 0) == (phase == "flying")
    assert 0 <= data["cookies"] <= 918264
    if percent == 50:
        assert data["carrots"] == 86940
        assert data["weight"] == 185000
        assert data["distance"] == 135285


def test_tour_targets():
    assert TARGETS == {
        "homes": 91_826_428,
        "chimneys": 18_365_284,
        "pies": 3_443_491,
        "carrots": 173_880,
        "cookies": 918_264,
        "milk": 22_957,
        "beer": 9_183,
        "wine": 1_721,
        "port": 3_443,
        "laughs": 135_000,
        "distance": round(168_125 * 1.609344),
    }
    start = calculate("pre_flight", 1, 60)
    end = calculate("landed", 0, 1)
    for key, target in TARGETS.items():
        assert start[key] == 0
        assert end[key] == target
    assert (start["weight"], end["weight"]) == (350_000, 20_000)


def test_liquid_precision():
    data = calculate("flying", 12_345, 1)
    assert [data[k] for k in ("milk", "beer", "wine", "port")] == [
        3148.9,
        1259.6,
        236.1,
        472.3,
    ]

"""Bound the optional Tracker view and check its public fallback."""

from types import SimpleNamespace as NS

import pytest

from custom_components.santa_mission_control.route_view import (
    public_next,
    recent_cities,
    route_preview,
)


def tracker(**changes):
    data = NS(
        state=NS(status="flying"),
        preview=True,
        next_index=1,
        stops=[NS(city=c, presents=1000) for c in "ABCDEFG"],
    )
    vars(data).update(changes)
    return NS(domain="santa_tracker", runtime_data=NS(data=data))


def test_read_only_window():
    entry = tracker()
    cities, goal = route_preview(entry, "flying", True)
    assert cities == list("BCDEF") and goal == 1000
    assert len(entry.runtime_data.data.stops) == 7
    assert route_preview(tracker(next_index=6), "flying", True) == (["G"], 1000)
    landed = tracker(state=NS(status="landed"))
    assert route_preview(landed, "landed", True) == ([], 1000)


@pytest.mark.parametrize("value", [True, -1, 0, None, "12", 1.5, 10**100])
def test_invalid_goal(value):
    entry = tracker()
    entry.runtime_data.data.stops[-1].presents = value
    assert route_preview(entry, "flying", True) == (list("BCDEF"), None)


@pytest.mark.parametrize("index", [None, -1, 7, True, 2.5, "1"])
def test_invalid_index(index):
    assert route_preview(tracker(next_index=index), "flying", True) == ([], 1000)


def test_missing_or_mismatched_runtime():
    wrong = tracker()
    wrong.domain = "other"
    unrelated = tracker()
    unrelated.runtime_data.config_entry = tracker()

    class Reloading:
        @property
        def data(self):
            raise RuntimeError("Not ready")

    for entry in (
        None,
        wrong,
        unrelated,
        NS(domain="santa_tracker", runtime_data=Reloading()),
        NS(domain="santa_tracker"),
        tracker(preview=False),
        tracker(preview=1),
        tracker(state=NS(status="landed")),
        tracker(stops=[]),
        tracker(stops="abc"),
        tracker(stops=None),
    ):
        assert route_preview(entry, "flying", True) == ([], None)


def test_invalid_runtime_stop_never_promotes_a_later_city():
    entry = tracker()
    entry.runtime_data.data.stops[2].city = "A" * 49
    assert route_preview(entry, "flying", True) == (["B"], 1000)
    entry.runtime_data.data.stops[1] = None
    assert route_preview(entry, "flying", True) == ([], 1000)


def test_public_next():
    dest = {"city": "Niš"}
    assert public_next("flying", dest, None) == ["Niš"]
    assert public_next("at_stop", dest, None) == []
    assert public_next("at_stop", dest, "Poznań, Poland") == ["Poznań"]
    assert public_next("pre_flight", dest, "London, UK") == ["London"]
    assert public_next("landed", dest, "London, UK") == []
    for invalid in ("unavailable", "unknown", "", 42, "A\nB", "A" * 49):
        assert public_next("flying", dest, invalid) == ["Niš"]


def test_recent_validation():
    assert recent_cities([{"city": c} for c in "ABCDEFG"]) == list("ABCDE")
    assert recent_cities([None, {}, {"city": "  São Paulo "}, {"city": 10}]) == [
        "São Paulo"
    ]
    for invalid in ("", " ", "A\nB", "X" * 49, "<b>City</b>", "unknown"):
        assert recent_cities([{"city": invalid}]) == []
    assert recent_cities("abc") == []

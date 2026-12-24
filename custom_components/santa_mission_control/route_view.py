"""Read a bounded view of Tracker destinations, without owning a route."""

from collections.abc import Mapping

LIMIT = 5


def _city(value) -> str | None:
    # Five names plus separators must fit in a 255-character HA state.
    if not isinstance(value, str) or not value.isprintable():
        return None
    name = value.strip()
    if (
        not 1 <= len(name) <= 48
        or name.lower() in ("unknown", "unavailable", "—")
        or "<" in name
        or ">" in name
    ):
        return None
    return name


def recent_cities(stops) -> list[str]:
    if not isinstance(stops, (list, tuple)):
        return []
    return [
        city
        for stop in stops[:LIMIT]
        if isinstance(stop, Mapping) and (city := _city(stop.get("city")))
    ]


def public_next(phase, to_stop, next_stop) -> list[str]:
    """Tracker reports 'city, region'; at a stop, to_stop is the current city."""
    if phase == "landed":
        return []
    if isinstance(next_stop, str) and (city := _city(next_stop.partition(",")[0])):
        return [city]
    return recent_cities([to_stop]) if phase == "flying" else []


def route_preview(entry, phase, preview) -> tuple[list[str], int | None]:
    """Optional TinyJettyApps 0.3.0 adapter; never export the raw snapshot."""
    try:
        if getattr(entry, "domain", None) != "santa_tracker":
            return [], None
        coordinator = getattr(entry, "runtime_data", None)
        if getattr(coordinator, "config_entry", entry) is not entry:
            return [], None
        data = getattr(coordinator, "data", None)
        state = getattr(data, "state", None)
        if (
            getattr(state, "status", None) != phase
            or getattr(data, "preview", None) is not preview
        ):
            return [], None
        stops = getattr(data, "stops", None)
        if not isinstance(stops, (list, tuple)) or not stops:
            return [], None
        goal = getattr(stops[-1], "presents", None)
        if type(goal) is not int or not 0 < goal < 2**53:
            goal = None  # Only JSON-safe positive integer counts.
        index = getattr(data, "next_index", None)
        cities = []
        if phase != "landed" and type(index) is int and 0 <= index < len(stops):
            for stop in stops[index : index + LIMIT]:
                city = _city(getattr(stop, "city", None))
                if not city:
                    break  # Don't present a later city as the next stop.
                cities.append(city)
        return cities, goal
    except Exception:  # noqa: BLE001
        # Foreign runtime properties may raise during reload or change across versions.
        return [], None

"""Follow registry-bound Tracker entities, including clock changes and reloads."""

import logging
from collections.abc import Mapping
from datetime import timedelta

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)
from homeassistant.util import dt

from . import DOMAIN, discover
from .route_view import public_next, recent_cities, route_preview
from .telemetry import LIQUIDS, TARGETS, calculate

UNITS = {
    **dict.fromkeys(TARGETS),
    "progress": "%",
    "elapsed": "s",
    "speed": "km/h",
    "altitude": "m",
    "weight": "t",
    **dict.fromkeys(LIQUIDS, "L"),
    "distance": "km",
    "recent_stops": None,
    "upcoming_stops": None,
    "preview": None,
}


def bind_sources(hass):
    """Extend discover's same-entry set with the optional next_stop sensor."""
    sources = discover(hass)
    if not sources:
        return {}, None
    registry = er.async_get(hass)
    location = registry.async_get(sources["location"])
    if not location or not location.config_entry_id:
        return sources, None
    source_id = location.config_entry_id
    for item in er.async_entries_for_config_entry(registry, source_id):
        if (
            item.domain == "sensor"
            and item.platform == "santa_tracker"
            and item.translation_key == "next_stop"
            and not item.disabled
        ):
            sources["next_stop"] = item.entity_id
            break
    return sources, source_id


def sample(hass, sources, source_id=None):
    if not sources:
        return None, None
    status, location, takeoff = (
        hass.states.get(sources[k]) for k in ("status", "location", "takeoff")
    )
    if any(
        s is None or s.state in (STATE_UNAVAILABLE, STATE_UNKNOWN)
        for s in (status, location, takeoff)
    ):
        return None, None
    phase = status.state
    preview = status.attributes.get("preview")
    attrs = location.attributes
    clock = attrs.get("clock")
    if (
        phase not in ("pre_flight", "flying", "at_stop", "landed")
        or not isinstance(preview, bool)
        or attrs.get("preview") is not preview
        or not isinstance(clock, Mapping)
    ):
        return None, None
    speed = clock.get("speed")
    try:
        start = dt.parse_datetime(takeoff.state)
    except ValueError, OverflowError:
        return None, None
    if (
        not start
        or not start.tzinfo
        or type(speed) not in (int, float)
        or speed not in (1, 60)
        or (not preview and speed != 1)
    ):
        return None, None
    data = calculate(phase, (dt.utcnow() - start).total_seconds(), speed)
    source = hass.config_entries.async_get_entry(source_id) if source_id else None
    upcoming, goal = route_preview(source, phase, preview)
    if not upcoming:
        nxt = hass.states.get(sources["next_stop"]) if "next_stop" in sources else None
        upcoming = public_next(phase, attrs.get("to_stop"), nxt.state if nxt else None)
    recent = recent_cities(attrs.get("recent_stops"))
    targets = TARGETS.copy()
    if goal is not None:
        targets["presents"] = goal
    data.update(
        preview="on" if preview else "off",
        recent_stops=", ".join(recent) or "—",
        upcoming_stops=", ".join(upcoming) or "—",
        attributes={
            "recent_stops": {"cities": recent},
            "upcoming_stops": {"cities": upcoming},
            "progress": {
                "targets": targets,
                "speed_multiplier": int(speed),
                "phase": phase,
            },
            "preview": {"source_entry_id": source_id} if source_id else {},
        },
    )
    interval = (2 if speed == 60 else 30) if phase in ("flying", "at_stop") else None
    return data, interval


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), name=DOMAIN, config_entry=entry
    )
    sources = {}
    source_id = None
    unsubscribe = timer = interval = None

    @callback
    def refresh(_=None):
        nonlocal interval, timer
        data, desired = sample(hass, sources, source_id)
        if interval != desired:
            if timer:
                timer()
            interval = desired
            timer = (
                async_track_time_interval(hass, refresh, timedelta(seconds=interval))
                if interval
                else None
            )
        if coordinator.data != data:
            coordinator.async_set_updated_data(data)

    @callback
    def bind(event=None):
        nonlocal sources, source_id, unsubscribe
        if event is not None:
            entity_id = event.data["entity_id"]
            if not entity_id.startswith("sensor."):
                return
            item = er.async_get(hass).async_get(entity_id)
            if entity_id not in sources.values() and (
                not item or item.platform != "santa_tracker"
            ):
                return
        sources, source_id = bind_sources(hass)
        if unsubscribe:
            unsubscribe()
        unsubscribe = (
            async_track_state_change_event(hass, list(sources.values()), refresh)
            if sources
            else None
        )
        refresh()

    @callback
    def cleanup():
        if unsubscribe:
            unsubscribe()
        if timer:
            timer()

    entry.async_on_unload(hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, bind))
    entry.async_on_unload(cleanup)
    bind()
    async_add_entities(
        MissionSensor(coordinator, entry, key, unit) for key, unit in UNITS.items()
    )


class MissionSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, key, unit):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = key.replace("_", " ").capitalize()
        self._attr_native_unit_of_measurement = unit
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Santa Mission Control"
        )

    @property
    def available(self):
        return self.coordinator.data is not None

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get(self.key)

    @property
    def extra_state_attributes(self):
        return (self.coordinator.data or {}).get("attributes", {}).get(self.key)

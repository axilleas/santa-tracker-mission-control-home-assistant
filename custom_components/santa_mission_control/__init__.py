"""Mission Control: a local companion to TinyJettyApps Santa Tracker."""

from pathlib import Path

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration

DOMAIN = "santa_mission_control"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR]
KEYS = {"status", "location", "takeoff"}


def discover(hass):
    registry = er.async_get(hass)
    for entry in hass.config_entries.async_entries("santa_tracker"):
        sources = {
            item.translation_key: item.entity_id
            for item in er.async_entries_for_config_entry(registry, entry.entry_id)
            if item.domain == "sensor"
            and item.platform == "santa_tracker"
            and item.translation_key in KEYS
            and not item.disabled
        }
        if sources.keys() == KEYS:
            return sources
    return {}


async def async_setup(hass, config):
    integration = await async_get_integration(hass, DOMAIN)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                f"/{DOMAIN}", str(Path(__file__).parent / "www"), cache_headers=False
            )
        ]
    )
    frontend.add_extra_js_url(
        hass, f"/{DOMAIN}/santa-mission-control-card.js?v={integration.version}"
    )
    return True


async def async_setup_entry(hass, entry):
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

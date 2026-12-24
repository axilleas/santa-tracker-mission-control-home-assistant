"""Exercise the installed integration through a temporary HA Core."""

import asyncio
import os
import re
import shutil
from pathlib import Path
from unittest.mock import patch

import aiohttp
import pytest
import yaml
from homeassistant import bootstrap, core, loader
from homeassistant.components.automation.config import async_validate_config_item
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er

from custom_components.santa_mission_control.telemetry import TARGETS

DOMAIN = "santa_mission_control"
ROOT = Path(__file__).resolve().parents[1]
TRACKER = os.getenv("SANTA_TRACKER_CHECKOUT")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "live",
    [
        False,
        pytest.param(
            True,
            marks=pytest.mark.skipif(
                not TRACKER, reason="Opt in with SANTA_TRACKER_CHECKOUT"
            ),
        ),
    ],
)
async def test_companion(tmp_path, unused_tcp_port, live, monkeypatch):
    components = tmp_path / "custom_components"
    shutil.copytree(ROOT / "custom_components", components)
    if live:
        shutil.copytree(
            Path(TRACKER) / "custom_components/santa_tracker",
            components / "santa_tracker",
        )
        monkeypatch.syspath_prepend(str(tmp_path))
    hass = core.HomeAssistant(str(tmp_path))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    states = hass.states

    async def begin(domain):
        return await entries.flow.async_init(domain, context={"source": "user"})

    async def add(domain):
        form = await begin(domain)
        assert form["type"] == "form", form
        result = await entries.flow.async_configure(form["flow_id"], {})
        await hass.async_block_till_done()
        entry = result["result"]
        assert entry.state == ConfigEntryState.LOADED, entry.state
        return entry

    try:
        with patch.object(
            bootstrap,
            "DEFAULT_INTEGRATIONS",
            {"sensor", "automation", "zone", "network", "frontend", "http"},
        ):
            assert await bootstrap.async_from_config_dict(
                {"http": {"server_host": "127.0.0.1", "server_port": unused_tcp_port}},
                hass,
            )
        await hass.async_start()
        entries = hass.config_entries
        assert (await begin(DOMAIN))["reason"] == "missing_tracker"
        if live:
            tracker = await add("santa_tracker")
            entry = await add(DOMAIN)
        else:
            sources = {
                key: "sensor.santa_" + key for key in ("location", "status", "takeoff")
            }
            states.async_set(sources["status"], "flying", {"preview": False})
            states.async_set(
                sources["location"],
                "In flight",
                {
                    "preview": False,
                    "clock": {"speed": 1},
                    "recent_stops": [{"city": "Lyon"}, {"city": "Bonn"}],
                    "to_stop": {"city": "Riga"},
                },
            )
            states.async_set(sources["takeoff"], "2026-12-24T10:00:00+00:00")
            with (
                patch(
                    "custom_components.santa_mission_control.config_flow.discover",
                    return_value=sources,
                ),
                patch(
                    "custom_components.santa_mission_control.sensor.discover",
                    return_value=sources,
                ),
            ):
                entry = await add(DOMAIN)
        assert (await begin(DOMAIN))["type"] == "abort"
        prefix = "sensor.santa_mission_control_"
        ids = [i for i in states.async_entity_ids() if i.startswith(prefix)]
        assert len(ids) == 19, ids

        def value(key):
            return states.get(prefix + key).state

        def attrs(key):
            return states.get(prefix + key).attributes

        assert value("preview") == "off", states.get("sensor.santa_location")
        assert attrs("distance")["unit_of_measurement"] == "km"
        for key in ("milk", "beer", "wine", "port"):
            assert attrs(key)["unit_of_measurement"] == "L"
        progress = attrs("progress")
        assert progress["speed_multiplier"] == 1
        assert progress["phase"] == states.get("sensor.santa_status").state
        assert progress["targets"]["distance"] == 270571
        for key in ("recent_stops", "upcoming_stops"):
            cities = attrs(key)["cities"]
            assert isinstance(cities, list) and len(cities) <= 5
            assert value(key) == (", ".join(cities) or "—")
        if not live:
            assert attrs("recent_stops")["cities"] == ["Lyon", "Bonn"]
            assert attrs("upcoming_stops")["cities"] == ["Riga"]
            assert "presents" not in progress["targets"]
        async with aiohttp.ClientSession() as session:
            for filename in [
                "cctv.html",
                "a1.mp4",
                "a2.mp4",
                "a3.mp4",
                "santa-mission-control-card.js",
            ]:
                async with session.get(
                    f"http://127.0.0.1:{unused_tcp_port}/{DOMAIN}/{filename}",
                    allow_redirects=False,
                ) as response:
                    assert response.status == 200
                    assert (
                        await response.read()
                        == (components / DOMAIN / "www" / filename).read_bytes()
                    )
        for path in (ROOT / "examples").glob("*.yaml"):
            text = path.read_text()
            config = yaml.safe_load(text)
            if "triggers" in config:
                assert await async_validate_config_item(hass, "automation", config)
            if live:
                assert set(re.findall(r"sensor\.santa_[a-z_]+", text)) <= set(
                    states.async_entity_ids()
                )
        if live:
            flow = await entries.options.async_init(tracker.entry_id)
            await entries.options.async_configure(flow["flow_id"], {"preview": "60x"})
            await hass.async_block_till_done()
            assert value("preview") == "on"
            assert attrs("preview")["source_entry_id"] == tracker.entry_id
            assert attrs("progress")["speed_multiplier"] == 60
            route = tracker.runtime_data.data
            assert attrs("progress")["targets"] == TARGETS | {
                "presents": route.stops[-1].presents
            }
            index = route.next_index
            expected = [s.city for s in route.stops[index : index + 5]]
            assert len(expected) == 5
            assert attrs("upcoming_stops")["cities"] == expected
            with patch(
                "custom_components.santa_mission_control.sensor.route_preview",
                return_value=([], None),
            ):
                er.async_get(hass).async_update_entity(
                    "sensor.santa_next_stop", new_entity_id="sensor.next_destination"
                )
                await hass.async_block_till_done()
                assert attrs("upcoming_stops")["cities"] == [
                    states.get("sensor.next_destination").state.partition(",")[0]
                ]
                assert attrs("progress")["targets"] == TARGETS
            elapsed = int(value("elapsed"))
            await asyncio.sleep(2.3)
            assert int(value("elapsed")) > elapsed
            er.async_get(hass).async_update_entity(
                "sensor.santa_location", new_entity_id="sensor.renamed"
            )
            await hass.async_block_till_done()
            assert value("preview") == "on"
            assert await entries.async_unload(tracker.entry_id)
            await hass.async_block_till_done()
            assert value("preview") == "unavailable"
            assert value("upcoming_stops") == "unavailable"
            assert "targets" not in attrs("progress")
            assert await entries.async_setup(tracker.entry_id)
            await hass.async_block_till_done()
            assert value("preview") == "on"
            assert len(attrs("upcoming_stops")["cities"]) == 5
            assert attrs("preview")["source_entry_id"] == tracker.entry_id
        else:
            states.async_set(sources["status"], "flying", {"preview": True})
            await hass.async_block_till_done()
            assert value("preview") == "unavailable"
            states.async_set(sources["status"], "flying", {"preview": False})
            await hass.async_block_till_done()
            assert value("preview") == "off"
            states.async_set(sources["location"], "unavailable")
            await hass.async_block_till_done()
            assert value("progress") == "unavailable"
        await entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
        assert not entries.async_entries(DOMAIN)
        assert not any(states.get(i) for i in ids)
    finally:
        await hass.async_stop(force=True)

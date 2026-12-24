"""Load and run the arrival blueprint in isolated Home Assistant Core."""

import shutil
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant import bootstrap, core, loader
from homeassistant.components import persistent_notification
from homeassistant.components.automation.config import async_validate_config_item
from homeassistant.components.automation.helpers import async_get_blueprints
from homeassistant.components.homeassistant.triggers import time as time_trigger
from homeassistant.util import dt as dt_util

ROOT = Path(__file__).resolve().parents[1]
PATH = "santa_mission_control/arrival.yaml"
FILE = Path("blueprints/automation") / PATH
ARRIVAL = "sensor.santa_arrival_at_home"
STATUS = "sensor.santa_status"
PREVIEW = "sensor.santa_mission_control_preview"
CUSTOM = {
    "arrival_sensor": "sensor.other_eta",
    "status_sensor": "sensor.other_status",
    "preview_sensor": "sensor.other_preview",
    "offset": "-00:15:00",
    "notification_actions": [{"event": "sleigh_nearby"}],
}


@pytest.mark.asyncio
async def test_arrival_blueprint(tmp_path):
    """Validate both instances and exercise real triggers without waiting for Christmas."""
    (tmp_path / FILE).parent.mkdir(parents=True)
    shutil.copyfile(ROOT / FILE, tmp_path / FILE)
    hass = core.HomeAssistant(str(tmp_path))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    instances = [
        {"alias": alias, "use_blueprint": {"path": PATH, "input": inputs}}
        for alias, inputs in [("Default arrival", {}), ("Custom arrival", CUSTOM)]
    ]
    try:
        with patch.object(bootstrap, "DEFAULT_INTEGRATIONS", {"automation"}):
            assert await bootstrap.async_from_config_dict(
                {"automation": instances}, hass
            )
        await hass.async_start()
        await hass.async_block_till_done()
        blueprint = await async_get_blueprints(hass).async_get_blueprint(PATH)
        assert blueprint.validate() is None
        for instance, entity, minutes in zip(
            instances, [ARRIVAL, CUSTOM["arrival_sensor"]], [30, 15], strict=True
        ):
            config = await async_validate_config_item(hass, "automation", instance)
            assert config["triggers"][0]["at"] == [
                {"entity_id": entity, "offset": -timedelta(minutes=minutes)}
            ]

        messages, events = [], []

        @core.callback
        def notified(_kind, notifications):
            messages.extend(notifications.values())

        persistent_notification.async_register_callback(hass, notified)
        hass.bus.async_listen("sleigh_nearby", events.append)
        set_state = hass.states.async_set

        async def schedule(entity, minutes):
            # Capture only the clock registration; HA schedules and runs the automation.
            eta = dt_util.utcnow() + timedelta(minutes=minutes, seconds=10)
            with patch.object(time_trigger, "async_track_point_in_time") as timer:
                set_state(entity, eta.isoformat(), {"device_class": "timestamp"})
                await hass.async_block_till_done()
            timer.assert_called_once()
            _, fire, when = timer.call_args.args
            assert when == eta - timedelta(minutes=minutes)

            async def run():
                fire(when)
                await hass.async_block_till_done()

            return run

        run = await schedule(ARRIVAL, 30)
        await run()  # Neither status nor preview exists yet.
        set_state(STATUS, "flying", {"preview": False})
        await run()
        for state in ("on", "unknown", "unavailable"):
            set_state(PREVIEW, state)
            await run()
        set_state(PREVIEW, "off")
        for phase in ("pre_flight", "landed", "unknown", "unavailable"):
            set_state(STATUS, phase, {"preview": False})
            await run()
        # Separate 0 from False: HA treats them as equal on consecutive updates.
        for attributes in ({}, {"preview": True}, {"preview": 0}, {"preview": "false"}):
            set_state(STATUS, "flying", attributes)
            await run()
        assert not messages and not events

        hass.states.async_remove(STATUS)
        await run()
        set_state(STATUS, "flying", {"preview": False})
        await hass.services.async_call(
            "automation",
            "trigger",
            {"entity_id": "automation.default_arrival", "skip_condition": True},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert not messages
        await run()
        assert len(messages) == 1 and messages[0]["title"] == "Santa Mission Control"
        assert "nearest route stop" in messages[0]["message"]
        # A stale callback must not notify if the ETA disappeared or became invalid.
        hass.states.async_remove(ARRIVAL)
        await run()
        for invalid in ("unknown", "unavailable", "bad date", "2000-01-01T00:00:00Z"):
            set_state(ARRIVAL, invalid, {"device_class": "timestamp"})
            await run()

        custom_run = await schedule(CUSTOM["arrival_sensor"], 15)
        await custom_run()
        assert not events
        set_state(CUSTOM["status_sensor"], "at_stop", {"preview": False})
        set_state(CUSTOM["preview_sensor"], "off")
        await custom_run()
        assert len(events) == 1 and len(messages) == 1
    finally:
        await hass.async_stop(force=True)

"""Configure a single local companion."""

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow

from . import DOMAIN, discover


class MissionFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if not discover(self.hass):
            return self.async_abort(reason="missing_tracker")
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=vol.Schema({}))
        return self.async_create_entry(title="Santa Mission Control", data={})

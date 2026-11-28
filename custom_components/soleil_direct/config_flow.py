"""Configure Soleil direct from the Home Assistant UI."""

import logging
from pathlib import Path

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN, PROFILE_DIRECTORY
from .coordinator import PROFILE_ERRORS, read_forecast

_LOGGER = logging.getLogger(__name__)


class SoleilDirectConfigFlow(ConfigFlow, domain=DOMAIN):
    """Validate the horizon profile before creating an entry."""

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> ConfigFlowResult:
        """Set up forecasting for the Home Assistant location."""
        errors = {}
        if user_input is not None:
            directory = Path(self.hass.config.path(PROFILE_DIRECTORY))
            try:
                await self.hass.async_add_executor_job(
                    read_forecast, directory, self.hass.config.time_zone
                )
            except FileNotFoundError:
                errors["base"] = "profile_missing"
            except PROFILE_ERRORS as err:
                _LOGGER.debug("Unable to load Soleil direct profile: %s", err)
                errors["base"] = "invalid_profile"
            else:
                return self.async_create_entry(title="Soleil direct", data={})

        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({}), errors=errors
        )

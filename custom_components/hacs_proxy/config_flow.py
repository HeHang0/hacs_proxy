from homeassistant import config_entries
from homeassistant.core import callback
import voluptuous as vol

from .const import CONF_ENABLE, CONF_PROXY, DOMAIN


class ProxyFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for HACS Proxy."""

    VERSION = 1

    def __init__(self):
        """Initialize."""
        self._errors = {}

    async def async_step_user(self, user_input=None):
        """Handle a flow initialized by the user."""
        self._errors = {}
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_ENABLE, default=True): bool,
                    vol.Required(CONF_PROXY): str,
                }
            ),
            errors=self._errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry=None):
        return ProxyOptionsFlowHandler(config_entry)


class ProxyOptionsFlowHandler(config_entries.OptionsFlow):
    """Options flow for HACS Proxy."""

    def __init__(self, config_entry=None):
        """Initialize.

        HA 2024.11+ provides self.config_entry itself and setting it on the
        instance is an error since HA 2025.12, so only keep a private
        fallback for older HA versions.
        """
        self._legacy_entry = config_entry

    @property
    def _entry(self):
        if self._legacy_entry is not None:
            return self._legacy_entry
        return self.config_entry

    async def async_step_init(self, user_input=None):
        """Manage the options."""
        return await self.async_step_user()

    async def async_step_user(self, user_input=None):
        """Handle the options form."""
        current = {**self._entry.data, **self._entry.options}

        if user_input is not None:
            # HA stores this in config_entry.options and the update listener
            # registered in async_setup_entry reloads the entry afterwards.
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_ENABLE, default=current.get(CONF_ENABLE, True)
                    ): bool,
                    vol.Required(
                        CONF_PROXY, default=current.get(CONF_PROXY, "")
                    ): str,
                }
            ),
            errors={},
        )

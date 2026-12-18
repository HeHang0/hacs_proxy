"""Provide info to system health."""
from homeassistant.components import system_health
from homeassistant.core import HomeAssistant, callback

from . import Proxy, get_target_manager


@callback
def async_register(hass: HomeAssistant, register: system_health.SystemHealthRegistration) -> None:
    """Register system health callbacks."""
    register.async_register_info(system_health_info)


async def system_health_info(hass):
    """Get info for the info page."""
    manager = get_target_manager(hass)

    return {
        "proxied": manager is not None
        and isinstance(getattr(manager, "session", None), Proxy)
    }

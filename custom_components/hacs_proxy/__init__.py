from __future__ import annotations

from typing import Any

from aiohttp.client import ClientSession
from aiohttp.typedefs import StrOrURL
from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import (
    CONF_ENABLE,
    CONF_PROXY,
    HACS_DOMAIN,
    MARKETPLACE_DOMAIN,
)


class Proxy:
    """Wrap an aiohttp session and send every request through a proxy."""

    def __init__(self, origin: ClientSession, proxy: str | None = None) -> None:
        self._origin = origin
        self._proxy_info = proxy or None

    def _kwargs(self, kwargs: dict[str, Any]) -> dict[str, Any]:
        """Inject the proxy unless the caller specified one explicitly."""
        if self._proxy_info:
            kwargs.setdefault("proxy", self._proxy_info)
        return kwargs

    # aiogithubapi calls session.request(), the catalog client calls session.get().
    def request(self, method: str, url: StrOrURL, **kwargs: Any):
        return self._origin.request(method, url, **self._kwargs(kwargs))

    def get(self, url: StrOrURL, **kwargs: Any):
        return self._origin.get(url, **self._kwargs(kwargs))

    def post(self, url: StrOrURL, **kwargs: Any):
        return self._origin.post(url, **self._kwargs(kwargs))

    def put(self, url: StrOrURL, **kwargs: Any):
        return self._origin.put(url, **self._kwargs(kwargs))

    def patch(self, url: StrOrURL, **kwargs: Any):
        return self._origin.patch(url, **self._kwargs(kwargs))

    def delete(self, url: StrOrURL, **kwargs: Any):
        return self._origin.delete(url, **self._kwargs(kwargs))

    def head(self, url: StrOrURL, **kwargs: Any):
        return self._origin.head(url, **self._kwargs(kwargs))

    def options(self, url: StrOrURL, **kwargs: Any):
        return self._origin.options(url, **self._kwargs(kwargs))

    def __getattr__(self, name: str) -> Any:
        """Delegate everything else to the wrapped session."""
        return getattr(self._origin, name)


def get_target_manager(hass: HomeAssistant) -> Any | None:
    """Return the loaded Marketplace manager, or legacy HACS on older cores."""
    for entry in hass.config_entries.async_loaded_entries(MARKETPLACE_DOMAIN):
        if (manager := getattr(entry, "runtime_data", None)) is not None:
            return manager
    return hass.data.get(HACS_DOMAIN)


def _session_targets(manager: Any) -> list[tuple[Any, str]]:
    """Return all (object, attribute) pairs where the integration keeps its HTTP session.

    Home Assistant Marketplace (the built-in replacement for HACS since 2026.11):
    - manager.session (file downloads)
    - manager.data_client._session (catalog client)
    - manager.githubapi._session / manager.githubapi._client._session (aiogithubapi)

    Legacy HACS 2.x additionally has:
    - hacs.github.client.session (legacy aiogithubapi GitHub client)
    """
    targets: list[tuple[Any, str]] = []

    def add(obj: Any, attr: str) -> None:
        if obj is not None and hasattr(obj, attr):
            targets.append((obj, attr))

    add(manager, "session")
    add(getattr(manager, "data_client", None), "_session")

    github_api = getattr(manager, "githubapi", None)
    add(github_api, "_session")
    add(getattr(github_api, "_client", None), "_session")

    legacy_github = getattr(manager, "github", None)
    add(getattr(legacy_github, "client", None), "session")
    add(legacy_github, "_session")
    add(getattr(legacy_github, "_client", None), "_session")

    return targets


def _read_config(config_entry: ConfigEntry) -> dict[str, Any]:
    """Config may live in data (initial setup) or options (options flow)."""
    return {**config_entry.data, **config_entry.options}


def _install_proxy(manager: Any, proxy: Proxy) -> None:
    """Replace every session reference the integration holds with the wrapper."""
    for obj, attr in _session_targets(manager):
        current = getattr(obj, attr, None)
        if isinstance(current, (ClientSession, Proxy)):
            setattr(obj, attr, proxy)


def _remove_proxy(manager: Any) -> None:
    """Restore the original aiohttp sessions."""
    for obj, attr in _session_targets(manager):
        current = getattr(obj, attr, None)
        if isinstance(current, Proxy):
            setattr(obj, attr, current._origin)


def _apply_proxy(manager: Any, config: dict[str, Any]) -> bool:
    """Apply the configured proxy to a manager. Return False if impossible."""
    if not config.get(CONF_ENABLE):
        return True

    proxy_url = (config.get(CONF_PROXY) or "").strip()
    if not proxy_url:
        return True

    session = getattr(manager, "session", None)
    origin = session._origin if isinstance(session, Proxy) else session
    if not isinstance(origin, ClientSession):
        return False

    _install_proxy(manager, Proxy(origin, proxy_url))
    return True


async def async_initialize_integration(
    hass: HomeAssistant,
    config_entry: ConfigEntry | None = None,
) -> bool:
    """Initialize the integration."""
    manager = get_target_manager(hass)
    if manager is None:
        raise ConfigEntryNotReady("Marketplace is not loaded")

    config = _read_config(config_entry) if config_entry is not None else {}
    if not _apply_proxy(manager, config):
        raise ConfigEntryNotReady("Marketplace HTTP session is not ready")
    return True


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Set up this integration using UI."""
    config_entry.async_on_unload(
        config_entry.add_update_listener(async_reload_entry)
    )

    @callback
    def _target_entry_changed(change_type: Any, entry: ConfigEntry) -> None:
        """Re-apply the proxy when Marketplace is reloaded (e.g. options changed)."""
        if entry.domain != MARKETPLACE_DOMAIN:
            return
        manager = getattr(entry, "runtime_data", None)
        if manager is not None:
            _apply_proxy(manager, _read_config(config_entry))

    config_entry.async_on_unload(
        async_dispatcher_connect(
            hass, SIGNAL_CONFIG_ENTRY_CHANGED, _target_entry_changed
        )
    )

    return await async_initialize_integration(hass=hass, config_entry=config_entry)


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Handle removal of an entry."""
    manager = get_target_manager(hass)
    if manager is not None:
        _remove_proxy(manager)
    return True


async def async_reload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """Reload this config entry when its options change."""
    await hass.config_entries.async_reload(config_entry.entry_id)

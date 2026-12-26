import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers import config_validation as cv
from homeassistant.loader import async_get_integration

from .const import DOMAIN, CONF_ENTRY_TYPE, TYPE_MASTER, TYPE_PUMP, MASTER_KEY, REVIEW_KEY
from .dashboard import (
    async_add_resource, async_hide_dashboard, async_setup_frontend, async_show_dashboard,
)

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD = "advanced-floor-heating-card.js"

PLATFORMS_ROOM = ["climate", "sensor", "number", "switch", "button", "select", "binary_sensor"]
PLATFORMS_MASTER = ["select", "number", "binary_sensor", "sensor", "button", "datetime"]
PLATFORMS_PUMP = ["sensor", "binary_sensor", "switch", "button", "number"]


def is_master(entry):
    return entry.data.get(CONF_ENTRY_TYPE) == TYPE_MASTER


def is_pump(entry):
    return entry.data.get(CONF_ENTRY_TYPE) == TYPE_PUMP


def platforms_for(entry):
    if is_master(entry):
        return PLATFORMS_MASTER
    if is_pump(entry):
        return PLATFORMS_PUMP
    return PLATFORMS_ROOM


async def async_setup(hass, config):
    """Gør termostatkortet og det fælles dashboard tilgængeligt."""
    url = f"/{DOMAIN}/{CARD}"
    path = Path(__file__).parent / "frontend" / CARD
    await hass.http.async_register_static_paths([StaticPathConfig(url, str(path), True)])
    version = (await async_get_integration(hass, DOMAIN)).version
    add_extra_js_url(hass, f"{url}?v={version}")
    await async_add_resource(hass, f"{url}?v={version}")
    await async_setup_frontend(hass, DOMAIN)
    return True


async def async_setup_entry(hass, entry):
    """Set up Advanced Floor Heating (et rum eller Masteren)."""
    hass.data.setdefault(DOMAIN, {})

    # Gennemgang, rapport og forslag (én gang for hele integrationen)
    if REVIEW_KEY not in hass.data[DOMAIN]:
        from .review import ReviewManager, async_register_services
        manager = ReviewManager(hass)
        hass.data[DOMAIN][REVIEW_KEY] = manager
        await manager.async_start()
        async_register_services(hass)

    if is_master(entry):
        from .master import MasterHub
        hub = MasterHub(hass, entry)
        hass.data[DOMAIN][MASTER_KEY] = hub
        await hub.async_start()
        entry.async_on_unload(hub.async_stop)
    elif is_pump(entry):
        from .pump import PumpGroupController
        controller = PumpGroupController(hass, entry)
        hass.data[DOMAIN][entry.entry_id] = controller
        await controller.async_start()
        entry.async_on_unload(controller.async_stop)
    platforms = platforms_for(entry)

    # Forward the setup to the platforms
    await hass.config_entries.async_forward_entry_setups(entry, platforms)

    # Listen for option updates (when you change PID settings in the UI)
    entry.async_on_unload(entry.add_update_listener(update_listener))
    async_show_dashboard(hass)

    return True


async def update_listener(hass, entry):
    """Handle options update and reload the entry automatically."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    """Unload a config entry and its platforms."""
    platforms = platforms_for(entry)
    unload_ok = await hass.config_entries.async_unload_platforms(entry, platforms)

    if unload_ok:
        hass.data[DOMAIN].pop(MASTER_KEY if is_master(entry) else entry.entry_id, None)

    return unload_ok


async def async_remove_entry(hass, entry):
    """Fjern det fælles dashboard sammen med den sidste Advanced-integration."""
    await async_hide_dashboard(hass, entry.entry_id)

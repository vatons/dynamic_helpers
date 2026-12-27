"""The Dynamic Helpers integration."""
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.discovery import async_load_platform

from .const import (
    ATTR_AMOUNT,
    ATTR_NAME,
    ATTR_VALUE,
    DOMAIN,
    SERVICE_GET,
    SERVICE_INCREMENT,
    SERVICE_REMOVE,
    SERVICE_SET,
)
from .storage import DynamicHelpersStorage, to_number

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]

# Service schemas
SERVICE_SET_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_NAME): cv.string,
        vol.Required(ATTR_VALUE): cv.match_all,
    }
)

SERVICE_INCREMENT_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_NAME): cv.string,
        vol.Optional(ATTR_AMOUNT, default=1): to_number,
    }
)

SERVICE_REMOVE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_NAME): cv.string,
    }
)

SERVICE_GET_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_NAME): cv.string,
    }
)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the Dynamic Helpers component."""
    # Initialize storage
    storage = DynamicHelpersStorage(hass)
    try:
        await storage.async_load()
    except Exception:
        _LOGGER.exception(
            "Could not load stored values. Dynamic Helpers will not start, "
            "so that the existing storage file is not overwritten"
        )
        return False

    # Store in hass.data
    hass.data[DOMAIN] = {
        "storage": storage,
    }

    async def handle_set(call: ServiceCall) -> None:
        """Handle the set service call."""
        name = call.data[ATTR_NAME]
        value = call.data[ATTR_VALUE]

        await storage.async_set(name, value)
        _LOGGER.info("Set '%s' to %s", name, value)

    async def handle_increment(call: ServiceCall) -> ServiceResponse:
        """Handle the increment service call."""
        name = call.data[ATTR_NAME]
        value = await storage.async_increment(name, call.data[ATTR_AMOUNT])
        _LOGGER.info("Incremented '%s' to %s", name, value)
        return {"name": name, "value": value}

    async def handle_remove(call: ServiceCall) -> None:
        """Handle the remove service call."""
        name = call.data[ATTR_NAME]

        if await storage.async_remove(name):
            _LOGGER.info("Removed '%s'", name)
        else:
            _LOGGER.warning("Attempted to remove non-existent value '%s'", name)

    async def handle_get(call: ServiceCall) -> ServiceResponse:
        """Handle the get service call."""
        name = call.data[ATTR_NAME]
        value = storage.get(name)

        if value is not None:
            _LOGGER.info("Retrieved '%s': %s", name, value)
            return {
                "name": name,
                "value": value,
            }
        else:
            _LOGGER.warning("Value '%s' not found", name)
            return {
                "name": name,
                "value": None,
                "error": "Value not found",
            }

    # Register services
    hass.services.async_register(
        DOMAIN, SERVICE_SET, handle_set, schema=SERVICE_SET_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_INCREMENT,
        handle_increment,
        schema=SERVICE_INCREMENT_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_REMOVE, handle_remove, schema=SERVICE_REMOVE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET,
        handle_get,
        schema=SERVICE_GET_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

    # Setup sensor platform
    await async_load_platform(hass, Platform.SENSOR, DOMAIN, {}, config)

    _LOGGER.info("Dynamic Helpers integration loaded with %d stored values", storage.count)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up from a config entry."""
    return True

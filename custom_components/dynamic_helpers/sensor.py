"""Sensor platform for Dynamic Helpers."""
import logging
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import STATE_ON, STATE_OFF
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType

from .const import ATTR_COUNT, ATTR_STORED_VALUES, DOMAIN, STATUS_SENSOR_NAME

_LOGGER = logging.getLogger(__name__)


async def async_setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    async_add_entities: AddEntitiesCallback,
    discovery_info: DiscoveryInfoType | None = None,
) -> None:
    """Set up the Dynamic Helpers sensor platform."""
    storage = hass.data[DOMAIN]["storage"]

    # Create single status sensor - all values stored as attributes
    status_sensor = DynamicHelpersStatusSensor(hass, storage)

    async_add_entities([status_sensor], True)

    # Store status sensor reference for updates
    hass.data[DOMAIN]["status_sensor"] = status_sensor

    _LOGGER.info("Dynamic Helpers status sensor created")


class DynamicHelpersStatusSensor(BinarySensorEntity):
    """Binary sensor showing status of Dynamic Helpers system."""

    def __init__(self, hass: HomeAssistant, storage) -> None:
        """Initialize the status sensor."""
        self.hass = hass
        self._storage = storage
        self._attr_name = STATUS_SENSOR_NAME
        self._attr_unique_id = f"{DOMAIN}_status"
        self._attr_device_class = "connectivity"

    @property
    def is_on(self) -> bool:
        """Return true if storage is loaded."""
        return self._storage.is_loaded

    @property
    def state(self) -> str:
        """Return the state."""
        return STATE_ON if self.is_on else STATE_OFF

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional attributes."""
        stored_values = self._storage.get_all()
        return {
            ATTR_COUNT: self._storage.count,
            ATTR_STORED_VALUES: stored_values,
            "loaded": self._storage.is_loaded,
        }

    @property
    def icon(self) -> str:
        """Return the icon."""
        return "mdi:database-check" if self.is_on else "mdi:database-remove"

    async def async_update(self) -> None:
        """Update the sensor."""
        # Status updates automatically based on storage state
        pass

"""Sensor platform for Dynamic Helpers."""
import logging
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import STATE_ON, STATE_OFF
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType

from .const import (
    ATTR_COUNT,
    ATTR_STORED_VALUES,
    DOMAIN,
    SIGNAL_VALUES_UPDATED,
    STATUS_SENSOR_NAME,
)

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

    async def async_added_to_hass(self) -> None:
        """Update the state whenever stored values change."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_VALUES_UPDATED, self._handle_values_updated
            )
        )

    @callback
    def _handle_values_updated(self) -> None:
        """Write the new values to the state machine."""
        self.async_write_ha_state()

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

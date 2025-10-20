"""Storage handler for Dynamic Helpers."""
import logging
from typing import Any, Dict

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import STORAGE_KEY, STORAGE_VERSION

_LOGGER = logging.getLogger(__name__)


class DynamicHelpersStorage:
    """Handle storage of dynamic helper values."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the storage handler."""
        self._hass = hass
        self._store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._data: Dict[str, Any] = {}
        self._loaded = False

    async def async_load(self) -> None:
        """Load stored data from disk."""
        try:
            data = await self._store.async_load()
            if data is not None:
                self._data = data
                _LOGGER.info("Loaded %d stored values", len(self._data))
            else:
                self._data = {}
                _LOGGER.info("No stored data found, starting fresh")
        except Exception as err:
            _LOGGER.error("Error loading stored data: %s", err)
            self._data = {}

        self._loaded = True

    async def async_save(self) -> None:
        """Save current data to disk."""
        try:
            await self._store.async_save(self._data)
            _LOGGER.debug("Saved %d values to storage", len(self._data))
        except Exception as err:
            _LOGGER.error("Error saving data: %s", err)

    def get(self, name: str) -> Any:
        """Get a stored value by name."""
        return self._data.get(name)

    async def async_set(self, name: str, value: Any) -> None:
        """Set a value and persist to disk."""
        self._data[name] = value
        await self.async_save()
        _LOGGER.debug("Set '%s' to %s", name, value)

    async def async_remove(self, name: str) -> bool:
        """Remove a stored value."""
        if name in self._data:
            del self._data[name]
            await self.async_save()
            _LOGGER.debug("Removed '%s'", name)
            return True
        return False

    def get_all(self) -> Dict[str, Any]:
        """Get all stored values."""
        return self._data.copy()

    @property
    def is_loaded(self) -> bool:
        """Return whether storage has been loaded."""
        return self._loaded

    @property
    def count(self) -> int:
        """Return the number of stored values."""
        return len(self._data)

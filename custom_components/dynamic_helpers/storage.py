"""Storage handler for Dynamic Helpers."""
import asyncio
import logging
import math
from collections.abc import Callable
from typing import Any, Dict

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.json import json_bytes
from homeassistant.helpers.storage import Store

from .const import SIGNAL_VALUES_UPDATED, STORAGE_KEY, STORAGE_VERSION

_LOGGER = logging.getLogger(__name__)


def to_number(value: Any) -> int | float:
    """Convert a value to a finite number, raising ValueError if it is not one."""
    if isinstance(value, bool):
        raise ValueError(f"{value!r} is not a number")
    if isinstance(value, int):
        return value
    try:
        if isinstance(value, str):
            try:
                return int(value)
            except ValueError:
                pass
        number = float(value)
    except (TypeError, ValueError, OverflowError) as err:
        raise ValueError(f"{value!r} is not a number") from err
    if not math.isfinite(number):
        raise ValueError(f"{value!r} is not a finite number")
    return number


class _ErrorTrackingStore(Store):
    """Store that remembers whether its last write failed.

    Store.async_save logs write errors and then returns normally, so callers
    cannot otherwise tell that nothing reached the disk.
    """

    write_error: Exception | None = None

    async def _async_write_data(self, *args: Any) -> None:
        """Write the data, recording any failure."""
        try:
            await super()._async_write_data(*args)
        except Exception as err:
            self.write_error = err
            raise


class DynamicHelpersStorage:
    """Handle storage of dynamic helper values."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize the storage handler."""
        self._hass = hass
        self._store = _ErrorTrackingStore(hass, STORAGE_VERSION, STORAGE_KEY)
        self._data: Dict[str, Any] = {}
        self._loaded = False
        self._lock = asyncio.Lock()

    async def async_load(self) -> None:
        """Load stored data from disk.

        Errors are raised rather than treated as an empty store: carrying on
        would overwrite the existing file on the next save.
        """
        data = await self._store.async_load()
        if data is None:
            _LOGGER.info("No stored data found, starting fresh")
            data = {}
        elif not isinstance(data, dict):
            raise HomeAssistantError(
                f"Expected a dictionary of values, found {type(data).__name__}"
            )
        else:
            _LOGGER.info("Loaded %d stored values", len(data))

        self._data = data
        self._loaded = True

    async def _async_commit(self, data: Dict[str, Any]) -> None:
        """Replace the data and persist it, reverting if it cannot be saved.

        Must be called with the lock held.
        """
        previous = self._data
        self._data = data
        self._store.write_error = None
        try:
            await self._store.async_save(data)
            if self._store.write_error is not None:
                raise self._store.write_error
        except Exception as err:
            self._data = previous
            raise HomeAssistantError(
                f"Could not save Dynamic Helpers values: {err}"
            ) from err
        finally:
            # Also runs if the caller is cancelled mid-write, where the new
            # data is kept because the write itself still completes.
            async_dispatcher_send(self._hass, SIGNAL_VALUES_UPDATED)
        _LOGGER.debug("Saved %d values to storage", len(data))

    async def _async_update(self, name: str, update: Callable[[Any], Any]) -> Any:
        """Atomically replace a value with update(current value)."""
        async with self._lock:
            value = update(self._data.get(name))
            try:
                json_bytes(value)
            except (TypeError, ValueError) as err:
                raise HomeAssistantError(
                    f"Value for '{name}' cannot be stored as JSON: {err}"
                ) from err
            await self._async_commit({**self._data, name: value})
            return value

    def get(self, name: str) -> Any:
        """Get a stored value by name."""
        return self._data.get(name)

    async def async_set(self, name: str, value: Any) -> None:
        """Set a value and persist to disk."""
        await self._async_update(name, lambda _: value)

    async def async_increment(self, name: str, amount: int | float) -> int | float:
        """Add to a numeric value, starting from 0, and return the result."""

        def add(current: Any) -> int | float:
            try:
                return to_number(0 if current is None else current) + amount
            except (ValueError, OverflowError) as err:
                raise HomeAssistantError(f"Cannot increment '{name}': {err}") from err

        return await self._async_update(name, add)

    async def async_remove(self, name: str) -> bool:
        """Remove a stored value."""
        async with self._lock:
            if name not in self._data:
                return False
            await self._async_commit(
                {key: value for key, value in self._data.items() if key != name}
            )
            return True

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

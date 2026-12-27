"""Tests for the Dynamic Helpers integration."""
import asyncio
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
import voluptuous as vol
import yaml
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.setup import async_setup_component
from homeassistant.util.file import WriteError

DOMAIN = "dynamic_helpers"
KEY = "dynamic_helpers.storage"
SENSOR = "sensor.dynamic_helpers_status"
ROOT = Path(__file__).parent.parent


def stored(data, version=1):
    """Build the contents of a storage file."""
    return {"version": version, "minor_version": 1, "key": KEY, "data": data}


async def setup(hass):
    """Set up the integration."""
    result = await async_setup_component(hass, DOMAIN, {DOMAIN: {}})
    await hass.async_block_till_done()
    return result


async def call(hass, service, response=False, **data):
    """Call one of the integration's services."""
    return await hass.services.async_call(
        DOMAIN, service, data, blocking=True, return_response=response
    )


def values(hass):
    """Return the values shown on the status sensor."""
    return hass.states.get(SENSOR).attributes["stored_values"]


async def test_set_get_remove(hass, hass_storage):
    """Values can be stored, read and removed."""
    assert await setup(hass)
    assert hass.states.get(SENSOR).state == "on"

    await call(hass, "set", name="a", value=[1, "two"])
    assert values(hass) == {"a": [1, "two"]}
    assert hass_storage[KEY]["data"] == {"a": [1, "two"]}
    assert await call(hass, "get", True, name="a") == {"name": "a", "value": [1, "two"]}

    await call(hass, "remove", name="a")
    assert values(hass) == {}
    assert hass_storage[KEY]["data"] == {}

    await call(hass, "remove", name="a")  # Already gone: only a warning


async def test_values_loaded_at_startup(hass, hass_storage):
    """Values from a previous run are available."""
    hass_storage[KEY] = stored({"a": 1})
    assert await setup(hass)
    assert values(hass) == {"a": 1}


@pytest.mark.parametrize(
    "contents", [stored({"old": "precious"}, version=2), stored(["not", "a", "dict"])]
)
async def test_failed_load_keeps_existing_data(hass, hass_storage, contents):
    """The integration refuses to start rather than overwrite unreadable data."""
    hass_storage[KEY] = contents
    assert not await setup(hass)
    assert not hass.services.has_service(DOMAIN, "set")
    assert hass_storage[KEY] == contents


@pytest.mark.parametrize("bad", [2**70, timedelta(hours=1), object()])
async def test_unserializable_value_rejected(hass, hass_storage, bad):
    """A bad value fails its own call and does not affect later saves."""
    assert await setup(hass)
    await call(hass, "set", name="a", value=1)

    with pytest.raises(HomeAssistantError, match="cannot be stored"):
        await call(hass, "set", name="a", value=bad)
    assert values(hass) == {"a": 1}

    await call(hass, "set", name="b", value=2)
    assert hass_storage[KEY]["data"] == {"a": 1, "b": 2}


@pytest.mark.parametrize("error", [WriteError("disk full"), OSError("disk full")])
@pytest.mark.parametrize(
    ("service", "data"),
    [
        ("set", {"name": "a", "value": 2}),
        ("increment", {"name": "a"}),
        ("remove", {"name": "a"}),
    ],
)
async def test_failed_write_raises_and_reverts(
    hass, hass_storage, error, service, data
):
    """Write failures reach the caller, and the old value is kept."""
    assert await setup(hass)
    await call(hass, "set", name="a", value=1)

    with (
        patch.object(Store, "_async_write_data", side_effect=error),
        pytest.raises(HomeAssistantError, match="disk full"),
    ):
        await call(hass, service, **data)
    assert values(hass) == {"a": 1}

    await call(hass, "set", name="b", value=2)
    assert hass_storage[KEY]["data"] == {"a": 1, "b": 2}


async def test_cancelled_set_keeps_value(hass, hass_storage):
    """Cancelling a caller mid-write keeps the value and releases the lock."""
    assert await setup(hass)
    started = asyncio.Event()

    async def hang(*args):
        started.set()
        await asyncio.Event().wait()

    with patch.object(Store, "_async_write_data", hang):
        task = asyncio.create_task(
            hass.data[DOMAIN]["storage"].async_set("a", 1)
        )
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert values(hass) == {"a": 1}

    await call(hass, "set", name="b", value=2)
    assert hass_storage[KEY]["data"] == {"a": 1, "b": 2}


async def test_parallel_increments_all_count(hass, hass_storage, slow_writes):
    """Simultaneous increments are not lost."""
    assert await setup(hass)
    await asyncio.gather(*(call(hass, "increment", name="c") for _ in range(20)))
    assert values(hass) == {"c": 20}
    assert hass_storage[KEY]["data"] == {"c": 20}


async def test_parallel_sets_all_saved(hass, hass_storage, slow_writes):
    """Simultaneous sets of different names are all saved."""
    assert await setup(hass)
    await asyncio.gather(*(call(hass, "set", name=f"v{i}", value=i) for i in range(20)))
    assert hass_storage[KEY]["data"] == {f"v{i}": i for i in range(20)}


@pytest.mark.parametrize(
    ("start", "amount", "expected"),
    [(5, 2, 7), (5, -7, -2), ("5", "1.5", 6.5), (None, 3, 3)],
)
async def test_increment_amounts(hass, hass_storage, start, amount, expected):
    """Increment accepts numbers and numeric strings, and returns the result."""
    assert await setup(hass)
    await call(hass, "set", name="c", value=start)
    result = await call(hass, "increment", True, name="c", amount=amount)
    assert result == {"name": "c", "value": expected}


@pytest.mark.parametrize("start", ["text", True, [1]])
async def test_increment_non_number(hass, hass_storage, start):
    """Incrementing something that is not a number fails and changes nothing."""
    assert await setup(hass)
    await call(hass, "set", name="c", value=start)
    with pytest.raises(HomeAssistantError, match="Cannot increment"):
        await call(hass, "increment", name="c")
    assert values(hass) == {"c": start}


@pytest.mark.parametrize("amount", ["text", True, "nan", float("inf")])
async def test_increment_invalid_amount(hass, hass_storage, amount):
    """The amount must be a finite number."""
    assert await setup(hass)
    with pytest.raises(vol.Invalid):
        await call(hass, "increment", name="c", amount=amount)


async def test_services_work_with_sensor_disabled(hass, hass_storage):
    """Disabling the status sensor does not break the services."""
    er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        "dynamic_helpers_status",
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    assert await setup(hass)
    assert hass.states.get(SENSOR) is None

    await call(hass, "set", name="a", value=1)
    await call(hass, "increment", name="a")
    assert hass_storage[KEY]["data"] == {"a": 2}
    await call(hass, "remove", name="a")
    assert hass_storage[KEY]["data"] == {}


@pytest.mark.parametrize("filename", ["README.md", "QUICKSTART.md"])
async def test_documented_departure_example(hass, hass_storage, filename):
    """The documented automation ignores restarts but records departures."""
    blocks = (ROOT / filename).read_text().split("```yaml\n")[1:]
    example = next(b for b in blocks if 'alias: "Track Departure"' in b)
    config = yaml.safe_load(example.split("```")[0])

    hass_storage[KEY] = stored({"departure_time": "original"})
    hass.states.async_set("group.all_persons", "unknown")
    assert await setup(hass)
    assert await async_setup_component(hass, "automation", config)
    await hass.async_block_till_done()

    hass.states.async_set("group.all_persons", "not_home")
    await hass.async_block_till_done()
    assert values(hass)["departure_time"] == "original"

    await call(hass, "remove", name="departure_time")
    hass.states.async_set("group.all_persons", "home")
    await hass.async_block_till_done()
    hass.states.async_set("group.all_persons", "not_home")
    await hass.async_block_till_done()
    assert "departure_time" in values(hass)

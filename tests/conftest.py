"""Shared test fixtures."""
import asyncio
from pathlib import Path
from unittest.mock import patch

import custom_components
import pytest
from homeassistant.helpers.storage import Store


@pytest.fixture(autouse=True)
def use_repo_integration(enable_custom_integrations, monkeypatch):
    """Load the integration from this repo.

    The test plugin ships its own custom_components package, which would
    otherwise hide ours.
    """
    path = Path(__file__).parent.parent / "custom_components"
    monkeypatch.setattr(custom_components, "__path__", [str(path)])


@pytest.fixture
def slow_writes(hass_storage):
    """Make writes yield to the event loop, as real disk writes do."""
    write = Store._async_write_data

    async def slow_write(store, *args):
        await asyncio.sleep(0.001)
        await write(store, *args)

    with patch.object(Store, "_async_write_data", slow_write):
        yield

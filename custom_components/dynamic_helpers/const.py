"""Constants for the Dynamic Helpers integration."""

DOMAIN = "dynamic_helpers"

# Storage
STORAGE_VERSION = 1
STORAGE_KEY = "dynamic_helpers.storage"

# Services
SERVICE_SET = "set"
SERVICE_REMOVE = "remove"
SERVICE_GET = "get"
SERVICE_INCREMENT = "increment"

# Dispatcher signal sent whenever stored values change
SIGNAL_VALUES_UPDATED = f"{DOMAIN}_values_updated"

# Sensor
STATUS_SENSOR_NAME = "dynamic_helpers_status"

# Attributes
ATTR_NAME = "name"
ATTR_VALUE = "value"
ATTR_AMOUNT = "amount"
ATTR_STORED_VALUES = "stored_values"
ATTR_COUNT = "count"

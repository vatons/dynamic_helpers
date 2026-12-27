# Project Structure

```
dynamic_helpers/
├── custom_components/
│   └── dynamic_helpers/
│       ├── __init__.py          # Main integration setup and service handlers
│       ├── const.py             # Constants and configuration
│       ├── manifest.json        # Home Assistant integration manifest
│       ├── sensor.py            # Binary status sensor
│       ├── services.yaml        # Service definitions for UI
│       └── storage.py           # Persistent storage handler
│
├── tests/                       # Automated tests
├── pytest.ini                   # Test configuration
├── requirements_test.txt        # Test dependencies
├── .gitignore                   # Git ignore file
├── hacs.json                    # HACS integration metadata
├── hld.txt                      # Original specification document
├── LICENSE                      # MIT License
├── QUICKSTART.md               # Quick start guide
├── README.md                    # Full documentation
└── STRUCTURE.md                # This file

```

## File Descriptions

### Core Integration Files

**custom_components/dynamic_helpers/__init__.py**
- Main entry point for the integration
- Registers four services: `set`, `increment`, `remove`, `get`
- Manages integration lifecycle
- No individual sensor creation (values stored as attributes)

**custom_components/dynamic_helpers/storage.py**
- Handles persistent storage using Home Assistant's Store API
- Saves data to `.storage/dynamic_helpers.storage`
- Provides async methods for get/set/remove operations
- Handles corrupted file recovery gracefully

**custom_components/dynamic_helpers/sensor.py**
- Single sensor: `DynamicHelpersStatusSensor` (binary sensor)
- Shows system status (on when loaded)
- All stored values available as attributes (`stored_values`)
- Listens for a signal from storage and updates when values change
- No individual sensors per value

**custom_components/dynamic_helpers/const.py**
- Domain name and storage configuration
- Service names
- Attribute keys for status sensor

**custom_components/dynamic_helpers/services.yaml**
- Service definitions for Home Assistant UI
- Provides user-friendly service descriptions
- Defines required fields and examples

**custom_components/dynamic_helpers/manifest.json**
- Integration metadata
- Version information
- HACS compatibility settings

### Documentation Files

**README.md**
- Complete documentation
- Installation instructions (HACS + Manual)
- Automation examples emphasizing restart-survival
- Pattern-based examples (departure tracking, counters, rate limiting, delta calculation)
- FAQ and troubleshooting

**QUICKSTART.md**
- 5-minute quick start guide
- Step-by-step installation
- Departure/return automation example
- Testing instructions
- Common debugging tips

### Configuration Files

**hacs.json**
- HACS repository configuration
- Minimum Home Assistant version
- Display settings

**.gitignore**
- Python artifacts
- IDE files
- OS-specific files
- Home Assistant logs

**LICENSE**
- MIT License for open source use

**hld.txt**
- Original product requirements document
- Problem statement and use cases

## Running the Tests

```bash
pip install -r requirements_test.txt
pytest
```

## How It Works

1. **Installation**: User installs via HACS or manually copies files
2. **Setup**: User adds `dynamic_helpers:` to configuration.yaml
3. **Loading**: On Home Assistant start:
   - Integration loads stored values from disk
   - Creates single binary status sensor
   - All values available as `stored_values` attribute
4. **Usage**: Automations call services to store/retrieve/remove values
5. **Persistence**: All changes are immediately saved to disk
6. **Restart**: After restart, all values are restored from disk

## Data Flow

```
Automation
    ↓
Service Call (set/increment/remove/get)
    ↓
__init__.py Service Handler
    ↓
storage.py (Save to disk)
    ↓
Update Status Sensor Attributes
    ↓
Values accessible via sensor.dynamic_helpers_status attributes
```

## Accessing Stored Values

```yaml
# Get all stored values
{% set values = state_attr('sensor.dynamic_helpers_status', 'stored_values') %}

# Access specific value
{{ values['my_value'] }}

# Check if value exists
{{ 'my_value' in values }}
```

## Key Design Decisions

1. **Simple Storage**: JSON file via Home Assistant's Store API
2. **Single Sensor**: All values stored as attributes on one binary sensor
3. **No Config Flow**: Simple YAML configuration
4. **No Dynamic Sensors**: Values only in attributes, not separate entities
5. **Status Tracking**: Binary sensor for system health monitoring
6. **Error Handling**: Graceful recovery from storage errors

## Why This Design?

- **Cleaner entity list**: Only 1 sensor instead of N+1
- **Simpler code**: No dynamic entity creation logic
- **Better performance**: Fewer entities for HA to track
- **Easier debugging**: All values visible in one place
- **Atomic updates**: All values updated together

## Future Enhancement Ideas

- Automatic value expiry (TTL)
- Timestamps on all values (created_at, updated_at)
- List operations (append/pop)
- Conditional set (set-if-not-exists)
- Bulk operations (set multiple values at once)

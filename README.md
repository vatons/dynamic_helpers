# Dynamic Helpers for Home Assistant

Store values that survive Home Assistant restarts. No more losing automation state during updates.

## The Problem

**Automations with delays and waits crash when Home Assistant restarts.**

Leave home at 11am → HA updates at 1pm → Return at 3pm → Your "welcome home" automation has no idea you ever left.

Traditional approaches:
- ❌ `delay` and `wait_for_trigger` die on restart
- ❌ Helpers require manual management and sometimes yaml editing
- ❌ Template sensors reset unless carefully configured

## The Solution

**Save state. Resume after restart.**

Call a service to store a value → It appears as a sensor automatically → Survives restarts.

No YAML configuration. No entity management. Just works.

## Quick Start

**Install:**
1. Add via HACS (recommended) or manually copy `custom_components/dynamic_helpers`
2. Add `dynamic_helpers:` to `configuration.yaml`
3. Restart Home Assistant

**Use:**
```yaml
# Save a value
service: dynamic_helpers.set
data:
  name: "last_departure"
  value: "{{ now().isoformat() }}"

# Read it from status sensor attributes
{{ state_attr('sensor.dynamic_helpers_status', 'stored_values')['last_departure'] }}

# Remove it
service: dynamic_helpers.remove
data:
  name: "last_departure"
```

## Example: Track Departure & Restore Lights

**Problem:** If HA restarts while you're away, you lose departure time and light states.

**Solution:**
```yaml
automation:
  # Save when you leave
  - alias: "Track Departure"
    trigger:
      - platform: state
        entity_id: group.all_persons
        from: "home"  # Without this, a restart while away can overwrite departure_time
        to: "not_home"
    action:
      - service: dynamic_helpers.set
        data:
          name: "departure_time"
          value: "{{ now().isoformat() }}"
      - service: dynamic_helpers.set
        data:
          name: "living_room_on"
          value: "{{ is_state('light.living_room', 'on') }}"

  # Restore when you return
  - alias: "Welcome Home"
    trigger:
      - platform: state
        entity_id: group.all_persons
        to: "home"
    condition:
      - condition: template
        value_template: "{{ 'departure_time' in state_attr('sensor.dynamic_helpers_status', 'stored_values') }}"
    action:
      - service: notify.notify
        data:
          message: >
            {% set values = state_attr('sensor.dynamic_helpers_status', 'stored_values') %}
            Welcome! Away for {{
              ((as_timestamp(now()) - as_timestamp(values['departure_time'])) / 3600) | round(1)
            }} hours
      - if:
          - condition: template
            value_template: "{{ state_attr('sensor.dynamic_helpers_status', 'stored_values')['living_room_on'] == true }}"
        then:
          - service: light.turn_on
            entity_id: light.living_room
      - service: dynamic_helpers.remove
        data:
          name: "departure_time"
      - service: dynamic_helpers.remove
        data:
          name: "living_room_on"
```

**Why this works:** Leave at 11am → HA restarts at 1pm → Return at 3pm → Still shows "Away for 4 hours" ✅

## More Patterns

### Daily Counter (Persists Through Restarts)
```yaml
# Increment
- service: dynamic_helpers.increment
  data:
    name: "motion_count"

# Reset at midnight
- service: dynamic_helpers.set
  data:
    name: "motion_count"
    value: 0
```

### Rate Limiting (Survives Restarts)
```yaml
# Only notify if last alert was >1 hour ago
condition:
  - condition: template
    value_template: >
      {% set values = state_attr('sensor.dynamic_helpers_status', 'stored_values') %}
      {% set last = values.get('last_alert') %}
      {{ last is none or (as_timestamp(now()) - as_timestamp(last)) > 3600 }}
action:
  - service: notify.notify
    data:
      message: "Alert!"
  - service: dynamic_helpers.set
    data:
      name: "last_alert"
      value: "{{ now().isoformat() }}"
```

### Calculate Delta (Works Through Restarts)
```yaml
# Start tracking
- service: dynamic_helpers.set
  data:
    name: "energy_start"
    value: "{{ states('sensor.energy_meter') }}"

# Later: calculate usage (even if HA restarted)
- service: notify.notify
  data:
    message: >
      {% set values = state_attr('sensor.dynamic_helpers_status', 'stored_values') %}
      Used {{ (states('sensor.energy_meter') | float - values['energy_start'] | float) | round(2) }} kWh
```

## Services

### `dynamic_helpers.set`
Save a value (creates sensor automatically).

If the value can't be stored or saved, the call fails and the previous value is kept.

### `dynamic_helpers.increment`
Add to a stored number (starts from 0 if it doesn't exist). `amount` defaults to 1 and can be negative.

Use this for counters rather than reading a value and calling `set`: simultaneous calls are all counted.

```yaml
service: dynamic_helpers.increment
data:
  name: "my_counter"
  amount: 5
```

### `dynamic_helpers.remove`
Delete a stored value.

### `dynamic_helpers.get`
Retrieve a value (returns response data).

```yaml
service: dynamic_helpers.get
data:
  name: "my_value"
response_variable: result
# Returns: {name: "my_value", value: ...}
```

## Accessing Values

All stored values are available as attributes on the status sensor:

```yaml
# Get all stored values
{% set values = state_attr('sensor.dynamic_helpers_status', 'stored_values') %}

# Access a specific value
{{ values['my_value'] }}

# Or directly
{{ state_attr('sensor.dynamic_helpers_status', 'stored_values')['my_value'] }}

# Check if value exists
{{ 'my_value' in state_attr('sensor.dynamic_helpers_status', 'stored_values') }}
```

**Status sensor:** `sensor.dynamic_helpers_status`
- State: `on` when loaded, `off` otherwise
- Attributes:
  - `count`: Number of stored values
  - `stored_values`: Dictionary of all values
  - `loaded`: Whether storage is loaded

## Debugging

**View all stored values:**
```yaml
{{ state_attr('sensor.dynamic_helpers_status', 'stored_values') }}
```

**Check storage file:**
```bash
cat .storage/dynamic_helpers.storage
```

**Integration won't start?**
If the storage file can't be loaded, Dynamic Helpers logs the error and stays off, so your saved values aren't overwritten.

## FAQ

**Q: Where is data stored?**
A: `.storage/dynamic_helpers.storage` (included in HA backups)

**Q: What can I store?**
A: Numbers, strings, timestamps, lists, dictionaries - anything JSON-serializable

**Q: How is this different from input helpers?**
A: No manual YAML editing, no entity creation, automatic sensors, simpler API

**Q: Will this slow down HA?**
A: No, storage is async and only writes when you set/remove values

## Support

- Issues: [GitHub Issues](https://github.com/vatons/dynamic_helpers/issues)
- Documentation: See `QUICKSTART.md` for detailed setup guide

## License

MIT License

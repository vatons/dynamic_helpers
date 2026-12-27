# Quick Start Guide - Dynamic Helpers

Get running in 5 minutes.

## Installation

### HACS (Recommended)
1. Add this repository as a custom repository in HACS
2. Search for "Dynamic Helpers"
3. Install
4. Restart Home Assistant

### Manual
```bash
cd /config
cp -r /path/to/dynamic_helpers/custom_components/dynamic_helpers custom_components/
```

## Setup

1. Add to `configuration.yaml`:
```yaml
dynamic_helpers:
```

2. Restart Home Assistant

3. Verify it loaded:
   - Go to Developer Tools → States
   - Search for `sensor.dynamic_helpers_status`
   - Should show "on"

## The Problem

**Automations with delays/waits die when Home Assistant restarts.**

Example that breaks:
```yaml
# ❌ Dies if HA restarts while waiting
automation:
  - alias: "Broken Welcome Home"
    trigger:
      - platform: state
        entity_id: group.all_persons
        to: "not_home"
    action:
      - wait_for_trigger:
          - platform: state
            entity_id: group.all_persons
            to: "home"
        timeout: "08:00:00"  # ← HA restart kills this
      - service: notify.notify
        data:
          message: "Welcome!"  # ← Never fires
```

**Dynamic Helpers fixes this:** Save state instead of waiting.

## Your First Automation

Track when you left home and restore lights - survives HA restarts:

```yaml
automation:
  # Save state when leaving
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
          name: "lights_on"
          value: "{{ is_state('light.living_room', 'on') }}"

  # Restore state when returning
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
            value_template: >
              {% set values = state_attr('sensor.dynamic_helpers_status', 'stored_values') %}
              {{ values['lights_on'] == true }}
        then:
          - service: light.turn_on
            entity_id: light.living_room
      - service: dynamic_helpers.remove
        data:
          name: "departure_time"
      - service: dynamic_helpers.remove
        data:
          name: "lights_on"
```

**Why this is better:**
- No `input_datetime` helper creation
- No `input_boolean` helper creation
- No YAML editing for entities
- All values stored as attributes on one sensor

**Survives restarts:**
- Leave at 11am
- HA updates at 1pm (you're still away)
- Return at 3pm
- Still shows "Away for 4 hours" ✅
- Lights still restore ✅

## Testing

1. Leave home (or manually set `group.all_persons` to `not_home`)
2. Check Developer Tools → States for `sensor.dynamic_helpers_status`
3. Look at the `stored_values` attribute - should contain `departure_time` and `lights_on`
4. **Restart Home Assistant**
5. Check `sensor.dynamic_helpers_status` again - values should still be there
6. Return home
7. Get accurate time-away message and lights restore

## Common Usage

### Save a value
```yaml
service: dynamic_helpers.set
data:
  name: "my_value"
  value: 123
```

### Read a value
```yaml
# Get all values
{% set values = state_attr('sensor.dynamic_helpers_status', 'stored_values') %}

# Access specific value
{{ values['my_value'] }}

# Check if exists
{{ 'my_value' in state_attr('sensor.dynamic_helpers_status', 'stored_values') }}
```

### Remove a value
```yaml
service: dynamic_helpers.remove
data:
  name: "my_value"
```

## Viewing Stored Values

All values are stored as attributes on `sensor.dynamic_helpers_status`:

- Go to Developer Tools → States
- Find `sensor.dynamic_helpers_status`
- Look at the `stored_values` attribute
- Shows all saved values as a dictionary

## Troubleshooting

**Integration not loading:**
- Check logs for errors
- Verify `configuration.yaml` has `dynamic_helpers:`
- Restart HA

**Values not persisting:**
- Check `.storage/dynamic_helpers.storage` exists
- Check HA logs for storage errors

**Values not appearing:**
- Values only appear after calling `dynamic_helpers.set`
- Check `sensor.dynamic_helpers_status` attributes
- Look for the `stored_values` attribute

## Next Steps

See `README.md` for more automation patterns and complete documentation.

Need help? [Open an issue](https://github.com/vatons/dynamic_helpers/issues)

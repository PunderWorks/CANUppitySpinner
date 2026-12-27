# CAN Uppity CAN Spinner: agent notes

Two PCBs for an R2-D2 periscope lifter. Read the board's README before changing it, and add decisions
there instead of re-deciding them:

- `PCB/rotary/`: ribbon to motor, encoder, light kit and Hall home sensor. Circuit done, layout started.
- `PCB/lifter/`: ESP32-S3 controller with CAN and UART. Requirements only.
- `PCB/libraries/stackup/parts.kdl`: parts shared by both boards.
- `PCB/datasheets/`: manufacturer datasheets, with sources in `manifest.json`.
- `scripts/spice/`: simulations. `scripts/pcb/`: the one-time rotary placement script.

## Hardware design

Hardware work follows the `pcb-design` skill. The KDL is the source of truth.

- Check: `stackup check PCB/rotary/stackup/board.kdl --locked` (Stackup CLI 0.3).
- Simulate: `python3 scripts/spice/hall_input.py`. Keep its values in step with `board.kdl`.
- After any KDL change, sync the `.kicad_pcb` with the Stackup plugin and commit both together.
  Never edit footprint nets by hand. Footprints record their KDL line, so reordering needs a resync.
- Mounting holes are KiCad `board_only` footprints. The sync leaves them alone.
- Don't rerun `scripts/pcb/place_rotary_v1.py` once routing starts.

## Related repos (siblings in `~/repos`)

- `R2UppitySpinner_ALT`: the ESP32 firmware the lifter board must run. `pin-map.h` has the pins.
- `PeriscopeLifter`: Greg Hulette's mechanical parts and KiCad boards. It has no license.
- `CANtina`, `WirelessCAN`, `DroidCANBridge`: our CAN circuits and connectors to reuse.
- `PunderCAN`: the DroneCAN library, including the motion safety stop.

## Before publishing

Nothing here is on GitHub yet, and no license is chosen. The rotary outline and connector positions
come from Greg's unlicensed repo: ask him first. The original Uppity Spinner repo, which includes
Mimir's Eagle board files, is LGPL-2.1.

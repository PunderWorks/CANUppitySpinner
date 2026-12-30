# CAN Uppity CAN Spinner: agent notes

Two PCBs for an R2-D2 periscope lifter. Read the board's README before changing it, and add decisions
there instead of re-deciding them:

- `PCB/rotary/`: ribbon to motor, encoder, light kit and Hall home sensor. v1.0 routed and reviewed, not ordered yet.
- `PCB/lifter/`: our own ESP32-S3 controller with CAN and UART. Circuit done, parts placed, not routed.
- `PCB/libraries/stackup/parts.kdl`: parts shared by both boards.
- `PCB/datasheets/`: manufacturer datasheets, with sources in `manifest.json`.
- `scripts/spice/`: simulations. `scripts/pcb/`: the one-time placement scripts, the ribbon header's 3D model and the production file export.

## Hardware design

Hardware work follows the `pcb-design` skill. The KDL is the source of truth.

- Check: `stackup check PCB/<board>/stackup/board.kdl --locked` for both boards (Stackup CLI 0.3).
- Simulate: `python3 scripts/spice/hall_input.py` (rotary), `lifter_inputs.py`,
  `lifter_power.py` and `reversed_ribbon.py` (both boards). Keep their values in step
  with each `board.kdl`.
- After any KDL change, sync the `.kicad_pcb` with the Stackup plugin and commit both together.
  Never edit footprint nets by hand. Footprints record their KDL line, so reordering needs a resync.
- After any change to a finished board, rerun `python3 scripts/pcb/export_production.py <board>` and commit its files.
  Its tests: `python3 -m unittest discover -s scripts/pcb`.
- CI (`.github/workflows/ci.yml`) runs the design checks, PCB sync, DRC, simulations and script tests with the Stackup CLI
  pinned in `ci/stackup`. DRC covers only routed boards: add the lifter to that step once it is routed. Add new
  simulations and jobs there too, and list new jobs in `ci-result`'s `needs`.
- Mounting holes are KiCad `board_only` footprints. The sync leaves them alone.
- Don't rerun the `scripts/pcb/place_*_v1.py` scripts once routing starts.

## Related repos (siblings in `~/repos`)

- `R2UppitySpinner_ALT`: the firmware the lifter board must run, with the pin map in the lifter README.
- `PeriscopeLifter`: Greg Hulette's mechanical parts and KiCad boards. It has no license file.
- `CANtina` (the lifter's CAN, UART and USB circuits), `WirelessCAN`, `DroidCANBridge`: our CAN circuits and connectors to reuse.
- `PunderCAN`: the DroneCAN library, including the motion safety stop.

## Publishing and license

The repo is public at [PunderWorks/CANUppitySpinner](https://github.com/PunderWorks/CANUppitySpinner). All changes go through pull requests.

- **No license yet.** Jessica will decide once PunderCAN is part of this project (2026-12-29). PunderCAN is MIT.
- **Greg's work:** the rotary outline, connector positions and some inner-layer routing come from his `PeriscopeLifter`
  repo. Jessica's decision (2026-12-29): his work is open source, so we use them and credit him. His README calls the
  project open source, but the repo has no license file.
- **The original Uppity Spinner repo**, which includes Mimir's Eagle board files, is LGPL-2.1.

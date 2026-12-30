# CAN Uppity CAN Spinner

Lifter and rotary boards for an R2-D2 periscope, based on the Uppity Spinner, with CAN bus, a two-way
UART and a Hall sensor for rotary home.

<p align="center">
  <img src="PCB/rotary/assets/rotary-v1.0-angle.png" alt="Render of the rotary board v1.0 at an angle: a blue ring-shaped board with the latching ribbon connector on the right, and the motor and light kit header and the white 3-pin Hall sensor connector on the left" width="49%">
  <img src="PCB/lifter/assets/lifter-v1.0-angle.png" alt="Render of the lifter board v1.0 at an angle: a blue rectangular board with the ESP32-S3 module and latching ribbon connector along the top, orange-levered power terminals on the left, and the motor header and USB-C on the right" width="49%">
</p>

| Board | Status |
|---|---|
| [Rotary](PCB/rotary/README.md) | v1.0 routed and reviewed. Not ordered or bench-tested yet |
| [Lifter](PCB/lifter/README.md) | v1.0 routed and reviewed. Not ordered or bench-tested yet |

Each board's circuit is written in [Stackup](https://github.com/stackup-eda/stackup) KDL. There are no
KiCad schematics. The layout is in KiCad 10, linked by a `.stackup_sch` file and synced with the
Stackup plugin.

## Credits

The Uppity Spinner is by Skelmir ([rimim](https://github.com/rimim),
[reeltwo](https://github.com/reeltwo/R2UppitySpinner)). The rotary board's outline and connector
positions match Greg Hulette's version in
[PeriscopeLifter](https://github.com/greghulette/PeriscopeLifter), so it fits the same mount. Some of its
inner-layer routing is adapted from his board too.

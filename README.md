# CAN Uppity CAN Spinner

Lifter and rotary boards for an R2-D2 periscope, based on the Uppity Spinner, with CAN bus, a two-way
UART and a Hall sensor for rotary home.

| Board | Status |
|---|---|
| [Rotary](PCB/rotary/README.md) | Circuit done and simulated. Parts placed, not routed |
| [Lifter](PCB/lifter/README.md) | Circuit done, parts placed, not routed |

Each board's circuit is written in [Stackup](https://github.com/stackup-eda/stackup) KDL. There are no
KiCad schematics. The layout is in KiCad 10, linked by a `.stackup_sch` file and synced with the
Stackup plugin.

## Credits

The Uppity Spinner is by Skelmir ([rimim](https://github.com/rimim),
[reeltwo](https://github.com/reeltwo/R2UppitySpinner)). The rotary board's outline and connector
positions match Greg Hulette's version in
[PeriscopeLifter](https://github.com/greghulette/PeriscopeLifter), so it fits the same mount.

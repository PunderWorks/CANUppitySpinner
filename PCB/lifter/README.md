# Lifter board

Requirements only. Nothing is designed yet.

## Direction

A new ESP32-S3 board that keeps the existing connectors and mechanical fit, not an edit of an existing
layout:

- The board in `PeriscopeLifter` (A-Star 328PB, MC33926) can't take CAN: the chip has no CAN controller
  and all 24 I/O pins are used. It also can't run the ESP32 firmware.
- The current board (ESP32-WROOM-32E, two TB9051FTG) has no public design files that we could find.
  Mimir has been asked for them. They would help but aren't needed.

## Requirements

- **MCU:** ESP32-S3. On the original ESP32's standard pin map, only GPIO4 is unassigned and not a strap
  pin, while UART TX and CAN TX/RX need three. The firmware will need porting to the S3.
- **CAN:** CANtina's circuit: TCAN334G, two JST-XH connectors (1 CAN_GND, 2 CANL, 3 CANH), 120 Ω
  terminator on a jumper. Support PunderCAN's safety stop.
- **UART:** TX and RX on a header with 5V and GND. The current board is receive-only.
- **I2C:** keep it broken out.
- **Motor drivers:** two Pololu TB9051FTG modules, as the firmware expects.
- **Power:** 12 V in, Pololu 5 V regulator module, 5 V output terminals.
- **Other inputs to keep:** lifter motor and encoder, top and bottom limits, the A/B/C trigger inputs,
  RC PPM, status LED.
- **Ribbon:** same pinout as the rotary board's J1. The two ends may be numbered in opposite order:
  check the real cable.
- **RTR_LIMIT:** pull-up to 3.3 V here, 4.7 kΩ to 10 kΩ. See the [rotary board](../rotary/README.md).
- **3.3 V safety:** encoders, light kit, limits, I2C and UART may see 5 V. Each one needs a checked level.

## Questions to settle first

- Which outline and mounting holes: the current ESP32 board's or Greg's?
- Should the top and bottom lifter limits also get Hall sensor connectors?
- Is the SD card variant needed? It changes the firmware's pin map.

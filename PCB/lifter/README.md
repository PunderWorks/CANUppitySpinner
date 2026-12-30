# Lifter board

Our own ESP32-S3 controller for the periscope, not a copy of the original (decided 2026-12-27). It runs
the R2UppitySpinner_ALT firmware with a new pin map, keeps the original's off-board connections and
behavior, and adds CAN and a two-way UART.

<p align="center">
  <img src="assets/lifter-v1.0-front.png" alt="Render of the lifter board v1.0 from the front: limit switch plugs, 5 V output and 12 V input down the left edge, the ESP32-S3 module and ribbon connector along the top, two UART plugs, the motor header and USB-C on the right, and two CAN plugs at the bottom" width="49%">
  <img src="assets/lifter-v1.0-back.png" alt="Render of the back of the lifter board v1.0, with every connector labeled, the lifter motor's wire colors, the ribbon note, the PunderWorks logo and a QR code for this repo" width="49%">
</p>

**Status:** the circuit is complete in [stackup/](stackup/board.kdl). The KiCad board is routed, with every
part on the front, and DRC is clean. It has had its [pre-order review](#review-for-v10-2026-12-30), and
a few items are [still to do](#still-to-do).

## Decisions

- **MCU: ESP32-S3-WROOM-1-N8** (8 MB flash, no PSRAM). Don't substitute an R8 module: it uses GPIO35-37
  inside, and the pin map needs them.
- **No I/O expander.** The original puts the light kit, triggers and motor enable on a PCF8574. The S3 has
  just enough pins without it, and the motor enable no longer depends on I2C working.
- **Motor enable is off by default.** 10 kΩ holds MOTOR_EN low until firmware runs. One pin enables both
  drivers; their active-low ENB pins are tied to GND.
- **The board is 5 mm taller than the original** (decided 2026-12-30): 82.7 x 59.5 mm. The extra height is at the top, to
  make room for tracks below the module. The screw holes and the power, lifter motor, CAN and USB plugs didn't move. The
  ribbon plug, antenna, limit plugs and UART plugs sit 5 mm higher, so check the clearance above the board.
- **It bolts in where the original does,** so the width, holes and most connector positions follow the original.
- **Motor drivers and 5 V regulator are on the board** (changed 2026-12-27 from plug-in Pololu modules), so it can
  stay close to the original's size. The cost is that a dead driver needs hot-air rework.
- **All parts are on the front,** so assembly is single-sided and the clearance behind the board only has to fit
  solder tails, as on the original.
- **The antenna overhangs the top edge** by 6 mm (the original's: about 5 mm), so there is no board under or beside it.
  The ribbon connector's housing is within Espressif's 15 mm clearance, as on the original. The project's copy of the
  module footprint keeps the copper keep-out but allows that connector.
- **The layout follows the original** where it can: limits, 5 V output and 12 V input down the left edge, ribbon on top,
  motor and USB on the right. The limit plugs take the space of the limit header and the unused trigger socket. The two CAN
  plugs are on the bottom edge between the screws (decided 2026-12-29).
- **Each limit switch has its own 2-pin plug** (decided 2026-12-30), instead of one 5-pin plug for both.
- **The limits' pull-ups and filters sit below their plugs,** not beside the module, and use GPIO16 and 17 instead of 4
  and 5 (2026-12-30). That leaves room for tracks down the module's left side.
- **Light kit outputs: SN74LVC3G07,** open-drain and not inverted, with weak pull-ups like the original's expander, so
  the firmware's levels carry over (low = on). Pull-ups on its inputs keep the lights off until firmware runs.
- **Status LED: Inolux IN-PI22TAT5R5G5B,** addressable, stocked at all four distributors. It runs from VSYS so it works
  on USB, and Q_LED shifts its data up from 3.3 V.
- **Drivers: two TB9051FTG,** the chip on the original's Pololu 2997 modules, so the firmware's motor tuning
  should carry over.
- **5 V regulator: AP64500,** using its datasheet's 12 V to 5 V circuit. Rate it at 4 A continuous, 5 A peak.
- **Power in and out are WAGO 2601-1102 lever terminals,** as on our other boards (decided 2026-12-30). They take 26 to
  14 AWG wire and are rated 10 A (UL). One 5 V terminal replaces the original's two 5 V outputs.
- **The two WAGOs are identical, so check the label before wiring.** 12 V wired into 5V OUT would probably destroy the
  electronics. The reverse-polarity protection doesn't cover that.
- **Signal plugs are keyed JST XH.** Two exceptions: the ribbon keeps its own connector, and the lifter motor keeps a pin
  header (decided 2026-12-29) because Pololu's motor lead comes with a Dupont socket fitted.
- **The placement follows the routing** (decided 2026-12-30), so the two motor drivers are laid out differently. The
  ribbon's buffers and filters sit between the ribbon plug and the module. The rotary driver is to their right, and its
  motor current runs back along the ribbon plug on B.Cu. The lifter driver has its inputs toward the module and its
  outputs toward its plug.
- **BOOT and RESET sit side by side** below the 3.3 V regulator (decided 2026-12-30).
- **No I2C, RC input or trigger inputs** (decided 2026-12-29). They aren't used, and the space is needed. The
  original's 5-pin socket below LIMIT is the trigger input (In A, In B, In C): grounding combinations of them runs
  stored sequences. UART and Wi-Fi commands can still run sequences.
- **Top and bottom limits are plain switches to GND.** Only the rotary home sensor is a Hall sensor.
- **Reverse polarity on the 12 V input** is blocked by a P-channel MOSFET (Q_REV, DMP4015SK3) that protects the
  whole board. The TVS is on the input side to protect Q_REV
  too, so it must stay bidirectional.
- **Fuse the 12 V lead at its source** (10 A). There is no fuse on the board.
- **USB-C on the S3's own USB,** so no CH340. USB powers the logic only, not the motors or 5 V outputs.
- **CAN is CANtina's circuit:** TCAN334G, two JST-XH (1 CAN_GND, 2 CANL, 3 CANH), 120 Ω on a jumper.
- **UART:** two sockets wired in parallel, for daisy-chaining, one above the other at the top right (decided 2026-12-30). They
  are one port, so only one device at a time can send to this board.
- **5V on every plug is an output.** Never feed 5 V in.

## Connectors

| Ref | Plug | Pins |
|---|---|---|
| J_PWR | WAGO 2601-1102, side entry | 1 12V, 2 GND |
| J_LMOT | 1x6 pin header, 2.54 mm, right-angle | 1 white ENA, 2 yellow ENB, 3 blue 5V, 4 green GND, 5 black motor 1, 6 red motor 2 |
| J_RIBBON | 2x5 latched ribbon header, right-angle | 1 RMOT1, 2 RMOT2, 3 GND, 4 5V, 5 LKIT_A, 6 RTR_LIMIT, 7 LKIT_B, 8 RTR_ENA, 9 LKIT_C, 10 RTR_ENB |
| J_5V | WAGO 2601-1102, side entry | 1 5V out, 2 GND. 4 A at most, shared with everything else on 5 V |
| J_TOP, J_BOT | JST XH 2 | 1 limit switch, 2 GND |
| J_UART1, J_UART2 | JST XH 4 | 1 GND, 2 5V out, 3 RX, 4 TX |
| J_CAN1, J_CAN2 | JST XH 3 | 1 CAN_GND, 2 CANL, 3 CANH |

- **Placement:** J_LMOT goes where the original's is, facing the right edge, with pin 1 (white) at the top. J_PWR
  goes on the left edge, below J_5V. J_TOP is in the top left corner with J_BOT below it. J_RIBBON is on the top edge and opens toward it,
  with its notch facing away from the board.
- **Both pin orders come from the labels on the original board** (photos, 2026-12-29). Seen from the front, the
  ribbon's top row is OUT2, +5V, LMT, ENA, ENB and its bottom row OUT1, GND, A, B, C, the same as Greg's board.
- **White is encoder A here.** The original labels that pin ENA. Pololu calls white output B, and Greg's older
  board has the two encoder lines swapped.
- **The motor header has no key.** Plugged in backwards it puts motor voltage on the encoder and can destroy it.
  Print the wire colors beside the pins.
- **The ribbon is not a pin 1 to pin 1 cable.** Lifter pin n goes to rotary pin 11-n, so a ready-made ribbon cable
  is a reversed one. Print this on both boards.
- **The two limit plugs are identical, so check the TOP and BOTTOM labels.** Swapped plugs report the wrong limit.
- Existing cables need new ends: 12 V, 5 V, limits and UART.
- The termination and UART level jumpers stay as plain pin headers.

## Pin map

| Use | GPIO | Original (standard build) |
|---|---|---|
| Lifter encoder A, B | 2, 1 | 34, 35 |
| Lifter PWM1, PWM2, DIAG | 9, 10, 11 | 32, 33, 36 |
| Lifter top, bottom limit | 16, 17 | 18, 19 |
| Rotary encoder A, B | 41, 42 | 27, 13 |
| Rotary PWM1, PWM2, DIAG | 12, 13, 14 | 25, 26, 39 |
| Rotary limit | 38 | 23 |
| Motor enable | 21 | Expander 4 (and inverted on 5) |
| Light kit A, B, C | 37, 36, 35 | Expander 1, 2, 3 |
| Status LED | 8 | 5 |
| UART TX, RX | 39, 40 | 0 (not wired), 16 |
| CAN TX, RX | 48, 47 | none |
| USB D-, D+ | 19, 20 | Fixed on the S3 |
| Boot button | 0 | |
| Left alone | 3, 45, 46 | Boot straps |
| Spare | 4, 5, 6, 7, 15, 18, 43, 44 | 43 prints the boot log at every reset |

- GPIO1-18 are driven low for about 60 µs at power-up, and GPIO18 also high (ESP32-S3 datasheet, Table
  2-2). GPIO21 isn't in that table, so the motors can't twitch.
- Most of these can swap during layout. Update this table and the firmware's `pin-map.h` together.

## Numbers

| Check | Result | Limit |
|---|---|---|
| VSYS | 4.20 to 5.25 V from the 5 V rail, down to 3.85 V on 4.4 V USB | LDO input 5.5 V max |
| 3.3 V load, worst case | about 0.42 A: S3 340 mA in Wi-Fi transmit, CAN 60 mA, the rest under 20 mA | LDO 1 A |
| LDO headroom on USB | 0.50 V | about 0.23 V typical dropout at 500 mA |
| LDO heat at that peak | 0.8 W at 5.25 V in. The average is far lower | Give the tab copper |
| 12 V input | 9 to 17 V | TVS stands off 18 V and clamps at 29.2 V; regulator 40 V, drivers 28 V (40 V for 0.5 s) |
| 12 V reversed | the board sees 0 V, down to -29 V in | Q_REV is rated 40 V |
| Q_REV loss | 0.8 W or less at 10 A | 36 °C/W on 1 inch² of copper |
| Q_REV gate in a 29.2 V surge | 12.6 V | 25 V |
| 5 V rail | 4.83 to 5.10 V | drivers need 4.5 to 5.5 V |
| 5 V regulator heat, 40 °C air | 94 °C junction at 4 A, 118 °C at 5 A | 125 °C |
| 5 V inductor peak at 5 A | 6.5 A | chip limit 6.8 A minimum, inductor saturates at 12 A |
| Motor current | drivers give 2.6 A continuous each and start limiting at about 6.5 A | 37D lifter motor stalls at 5.5 A |
| Driver inputs | 2.38 V high, 0.33 V low, worst case | VIH 1.75 V, VIL 0.75 V |
| DIAG at the MCU | 3.20 V or more when high | VIH 2.44 V |
| USB power only | up to 4.3 mA from the MCU into the unpowered drivers | limited by 4.7 kΩ per input |
| Encoder low, with motor noise | 0.27 V lifter, 0.71 V rotary | VT- 0.8 V |
| Encoder high, with motor noise | 4.2 V | VT+ 2.0 V |
| Limit release | 1.5 ms to a valid high | 5 ms (our target) |
| Light kit output low | 0.4 V or less at 16 mA. 0.53 V at the light kit, through the rotary board's 2.2 kΩ | 0.8 V (5 V TTL input, assumed) |
| Status LED data | 0.22 to 5.21 V at 5.25 V VSYS, pulses within 25 ns | VIL 1.68 V, VIH 3.57 V, ±150 ns |
| Status LED supply on 4.4 V USB | 3.85 V | rated 3.5 to 5.5 V, but specified from 4.5 V, so it may be dim |
| UART TX low, 5 V setting | about 0.4 V | 1.5 V (5 V AVR input) |
| UART TX high, 3.3 V setting | 3.25 V or more | 3.0 V (5 V AVR input) |
| UART rise time constant, 100 pF cable | 0.5 µs or less | 8.7 µs per bit at 115200 baud |

The reverse and Q_REV rows are simulated by `scripts/spice/lifter_power.py` with a generic MOSFET model.
The encoder, limit and LED data rows are simulated, and the driver and 5 V rows calculated, by `scripts/spice/lifter_inputs.py`.
Motor noise is 12 V edges through an assumed 50 pF. Without the 1 nF capacitors the encoder checks fail.

J_VIO sets the UART level. 3.3 V is the default, and in that position RX also accepts a 5 V sender. Use
5 V only for devices that need it.

## Firmware changes needed

Nothing here has been compiled for the S3 yet.

- An ESP32-S3 environment in `platformio.ini`, without `-mfix-esp32-psram-cache-issue`.
- A third section in `pin-map.h` with the table above, and no `USE_I2C_GPIO_EXPANDER`.
- **Remove or guard `Wire.begin()`** in `setup()`. With no pins given, the S3 uses GPIO8 and 9, which here are the
  status LED and lifter PWM1.
- Trigger and RC code made optional: `PIN_INPUT_A` to `C` and `PIN_PPMIN_RC` don't exist here. `readInputHeaders()`
  must return 0, and RC mode must stay off.
- `PIN_MOTOR_ENB` made optional: the firmware drives it now, and this board has no such pin.
- USB serial on the S3's own USB (`ARDUINO_USB_CDC_ON_BOOT`).
- Reversed-ribbon check before the rotary motor is first enabled: with MOTOR_EN off, switch LKIT_C on and off. If
  RTR_ENB follows it, the motor winding is joining them and the plug is on backwards: keep the motor off and
  report it. This is the only protection for an original rotary board. It needs the motor plugged in.
- PunderCAN: node ID, commands and status, and its safety stop.

## Copper pours

| Layer | Copper |
|---|---|
| F.Cu | GND, with local pours for 12V_IN, 12V, SW_5V, 5V, 3V3 and the motor outputs |
| In1 (GND) | GND only. Keep tracks off it |
| In2 (PWR) | 5V, with a 3V3 island from U_3V3 to under the module, and a 12V island from Q_REV to both drivers. Keep tracks off it |
| B.Cu | GND, with 12V_IN under Q_REV, both rotary motor outputs along the ribbon plug and one lifter motor output |

- **Keep signals out of the power and motor pours.** The narrowest parts of the motor paths are 0.7 to 0.9 mm: at the
  driver pins, and in RMOT1 on B.Cu near (144.9, 63), where a second path runs beside it. Keep vias and tracks out of the pours.
- **12V_IN stays clear of the left mounting screw's head.**
- **Pads in the 12V_IN, 5V OUT and motor pours connect solidly** on the outer layers, so those plugs need a hot iron.
- **GND vias** under U_5V's pad and beside the power capacitors carry heat and return current to In1. Stitching vias join the outer GND pours to In1. New ones must not cut or narrow the In2 pours.

## Track widths

| Net class | Nets | Track | Via (pad / hole) |
|---|---|---|---|
| Default | all other signals | 0.2 mm | 0.6 / 0.3 mm |
| CAN | CANH, CANL and the termination jumper | 0.3 mm | 0.6 / 0.3 mm |
| USB | USB_DP, USB_DM | 0.2 mm | 0.6 / 0.3 mm |
| Supply | 5V, +3V3, VSYS, VBUS, BST_5V, GND, CAN_GND | 0.5 mm | 0.6 / 0.3 mm |
| Power | 12V, 12V_IN, SW_5V | 1.0 mm | 0.8 / 0.4 mm |
| Motor | LMOT1, LMOT2, RMOT1, RMOT2 | 2.0 mm, as on the rotary board | 0.8 / 0.4 mm |

The pours carry the high currents, so Power and Motor tracks are only for additions. A track that starts at a driver's
12 V or motor pin must be 0.5 mm or less there.

## Still to do

- **Clearance above the board:** measure it. The ribbon plug and antenna sit 5 mm higher than on the original.
- **Version and date:** they are on both sides of the board and in its title block. Update them for each order.
- **QR code:** it opens this repo on GitHub, and scans from a render. Test it on the first real board.

## Review for v1.0 (2026-12-30)

| Check | Result |
|---|---|
| `stackup check --locked`, PCB sync, DRC | No findings, in sync, 0 violations, 0 unconnected |
| Simulations | All limits met (all four scripts) |
| Footprints against the makers' drawings | TB9051FTG, AP64500, SN74LVC3G07, DMP4015SK3, SRP7050TA, MF-NSMF, TS-1187A, the LED and the WAGOs match. The ESP32 pads are KiCad's own |
| Pin numbers against the datasheets | TB9051FTG, AP64500 and the LED match |
| Decoupling | Every supply pin's 100 nF is within 2 mm, and 0.7 to 1.2 mm at the drivers and the 5 V regulator |
| Screw heads | No copper except GND within 3 mm of either hole's center, on either outer layer |
| BOM | Every line has a part number |
| Fiducials and test points | None. Ask the assembler to add rails with fiducials |

Voltage drop in the copper, from a resistance model of the real pours, tracks and vias (0.5 oz inner copper, 60 °C):

| Path | Current | Drop |
|---|---|---|
| 12 V plug to Q_REV | 10 A | 14 mV |
| Q_REV to the lifter driver | 5.5 A | 54 mV |
| Q_REV to the rotary driver | 5 A | 77 mV |
| Lifter driver to its plug, each lead | 5.5 A (stalled) | 18 to 19 mV |
| Rotary driver to the ribbon plug, each lead | 5 A (stalled) | 33 to 41 mV |
| 5 V regulator to 5V OUT | 4 A | 3 mV |

**Check in the placement preview:** pin 1 on the ICs, the stripes on D2, D3, D4, C16 and C21, and D7. D7's cut corner marks pin 2, not pin 1.

## Production files

Upload one set, for whichever fab makes the board:

| Fab | File | Use |
|---|---|---|
| PCBWay | [`lifter.kicad_pcb.zip`](lifter.kicad_pcb.zip) | The whole order in one file: Gerbers, drills, netlist, BOM and positions |
| JLCPCB | `production/jlcpcb/lifter_1_0.zip` | Gerbers and drills |
| JLCPCB | `production/jlcpcb/lifter_1_0_bom.csv`, `lifter_1_0_positions.csv` | Assembly BOM and placement file, with parts turned to match JLCPCB's library |
| Any other | `production/gerbers/lifter-gerbers.zip` | Gerbers, drills, the job file and an IPC-D-356 netlist |
| Any other | `production/bom/lifter-bom-assembly.csv`, `production/placement/lifter-pos.csv` | BOM and placement for the 111 parts the assembler fits |

`production/bom/lifter-bom.csv` is the full purchasing BOM. `production/misc/` (STEP model and DRC report) stays local.

**Order settings:** 82.7 x 59.5 mm, 4 layers, 1.6 mm, 1 oz outer and 0.5 oz inner copper, ENIG, blue solder mask, white
silkscreen, tented vias, assembly on the top only. Ask the assembler to add rails with fiducials.

**Fitted by hand:** every connector and pin header except USB-C (J1, J2 and J4 to J13), and the two jumper shunts.

Regenerate everything after any board or KDL change, with KiCad 10 and both fabs' plugins installed:

```sh
python3 scripts/pcb/export_production.py lifter
```

It never changes the board. It stops if DRC finds an error, or if the BOMs and placement files don't list the same parts.

## Reversed ribbon

A home-made cable with one plug crimped on backwards burnt out the light kit twice. The plugs are keyed, but that
can't stop a plug being crimped the wrong way round. A correct cable joins lifter pin n to rotary pin 11-n. A
reversed one joins pin n to pin n, so the 12 V motor drive lands on LKIT_C and RTR_ENB, and 5V on LKIT_B.

**Decided 2026-12-27:** keep the original 10-wire ribbon and pinout, so people can swap boards, and make a reversed
cable harmless instead. A symmetric 14-wire pinout was considered and dropped for that reason.

- **Rotary board:** 2.2 kΩ in series with each encoder and light kit line, and a clamp array on four of them.
- **Lifter board:** clamp arrays on the ribbon's logic lines, and a 5 V tolerant buffer on the home sensor line.

Simulated by `scripts/spice/reversed_ribbon.py`, with a stand-in light kit and encoder:

| Reversed, worst case | Original wiring | Ours | Limit |
|---|---|---|---|
| Light kit pin, 12 V supply | 820 mA | 2.5 mA | 10 mA (our target) |
| Lifter logic, 17 V supply | | 5.9 V | 6.5 V |
| Series resistors, 17 V supply | | 0.12 W (1206) | 0.25 W |

The periscope won't work with the cable reversed, but nothing should be damaged. **An original rotary board has no
such resistors,** so with one of those only the [firmware check](#firmware-changes-needed) protects the lights.

## Measured on the original (2026-12-29)

| | |
|---|---|
| Outline | 82.7 mm wide, 54.5 mm tall |
| Screw holes, seen from the front | centers 21.9 and 59.65 mm from the left edge (37.75 mm apart) |
| Hole height | center 2.3 to 2.4 mm above the bottom edge, hole about 3.4 mm, from the first photo. Judged by eye as 3 mm with the screws in. Greg's older board has 3.5 mm |
| Screw size | 3 mm |
| Ribbon cable | same edge wire at the ENB end of both boards, so lifter pin n reaches rotary pin 11-n as designed (photos) |
| Rotary board | Greg's, version 1.0. Its labels match our J1 pinout |
| Ribbon connector | top edge, center 41.5 mm from the left, housing overhanging the edge (photo, within about 1 mm) |
| Wi-Fi module | center 21 mm from the left, antenna overhanging the top edge by about 5 mm (photo) |
| Limit header | 2x2 pins in the top left corner, with the trigger socket right below it (photo) |
| Motor plug | right edge, center about 30 mm below the top (same photo) |

**Screw holes are upright slots,** 3.2 mm wide and 4.0 mm tall, centered 2.65 mm above the bottom edge. They take a 3 mm
screw centered anywhere from 2.15 to 3.15 mm up. They leave 0.65 mm of board below, the same as the original's holes.

The photo numbers come from flattening the first photo to the measured outline. The screw hole spacing it gives is
within 0.5 mm of the calipers.

## Measurements still needed

1. **LIMIT header:** which two pins are the top switch and which are GND.
2. **RTR_LIMIT:** where ribbon RTR_LIMIT goes (ESP32 GPIO23 or the expander's pin 10), and its idle voltage.
3. **Light kit A, B, C:** voltage when idle, light kit connected. The expander's supply voltage too.

## Bench checks

- First power-up on a current-limited supply with no motors, ribbon or other plugs: check 5 V and 3.3 V, then
  load 5 V to 4 A and check the regulator's temperature and ripple. Its loop has not been simulated.
- Check MOTOR_EN stays low through reset, and that the lifter starts upward. If a motor runs backwards, swap its
  two PWM pins in the firmware's `pin-map.h`.

## Parts to watch

Stock checked 2026-12-30.

| Part | Stock |
|---|---|
| TB9051FTG,EL, two per board | Mouser 3,143, DigiKey 2,130, LCSC and JLCPCB 134. The only source is Toshiba |
| AP64500SP-13 | JLCPCB 4,889, LCSC 4,518, DigiKey 2,729, Mouser 792 |
| SN74LVC3G07DCTR | LCSC and JLCPCB 17,734, DigiKey 3,661, Mouser 2,149 |
| SRP7050TA-3R3M | DigiKey 1,465, LCSC and JLCPCB 14, Mouser 0 |
| SRV05-4MR6T1G, two per board | DigiKey 52,500, Mouser 131, JLCPCB 1 of onsemi's (C604719). The rest there are TECH PUBLIC's |
| DMP4015SK3-13 | Mouser 28,604, DigiKey 5,398, LCSC and JLCPCB 200 |
| IN-PI22TAT5R5G5B status LED | DigiKey 56,768, Mouser 10,394, JLCPCB 6,100, LCSC 6,022 |
| 1761607-3 ribbon header. 2-1761607-3 is the same part in blue | Mouser 352 (1,170 due 2027-01-25), DigiKey 92, LCSC and JLCPCB 0. About $7 |
| 61300611021 motor header | Mouser 9,647, DigiKey 3,717, JLCPCB 22. Any 1x6 right-angle header fits |
| WAGO 2601-1102, two per board | JLCPCB 6,608, DigiKey 5,386, Mouser 0 (3,000 due 2027-03-05) |

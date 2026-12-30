# Rotary board

Carries the ribbon from the lifter board to the rotary motor, encoder, light kit and home sensor. It
uses the same pinouts, outline and connector positions as Greg Hulette's Uppity Spinner rotary board.
The change is J3: a 3-pin Hall sensor connector in place of the 2-pin limit switch header.

<p align="center">
  <img src="assets/rotary-v1.0-front.png" alt="Render of the rotary board v1.0 from the front: motor and light kit header J2 and Hall sensor connector J3 on the left, ribbon connector J1 with its protection resistors and D1 on the right" width="49%">
  <img src="assets/rotary-v1.0-back.png" alt="Render of the back of the rotary board v1.0, with every connector pin labeled and the ribbon note under J1" width="49%">
</p>

## Connectors

| J1 ribbon | Net | J2 motor and lights |
|---|---|---|
| 1 | RTR_ENB (encoder B) | 1 |
| 2 | LKIT_C | 12 |
| 3 | RTR_ENA (encoder A) | 3 |
| 4 | LKIT_B | 10 |
| 5 | RTR_LIMIT | |
| 6 | LKIT_A | 8 |
| 7 | 5V | 5, 6 |
| 8 | GND | 2, 4, 7 |
| 9 | RMOT2 | 11 |
| 10 | RMOT1 | 9 |

**Other rotary boards.** Checked in the published board files on 2026-12-29:

| J1 pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Ours, Greg's, Mimir's since October 2021 | ENB | C | ENA | B | LIMIT | A | 5V | GND | MOT2 | MOT1 |
| Mimir's June 2021 | C | ENB | B | ENA | A | LIMIT | GND | 5V | MOT1 | MOT2 |

- Mimir's connector is on the opposite side of the board from Greg's, so from the front its pads are the mirror image.
- A cable made for the June 2021 board must not be used with ours. Mimir's README gives the same warning.
- Every published lifter board has the same ribbon pinout, and ours matches it.
- Mimir's V3 rotary has no published files, so its pin order is unconfirmed.

**J3 Hall sensor** (JST-XH, mates with XHP-3): 1 = 5V, 2 = GND, 3 = signal. This is the lead order of
a TO-92 DRV5033.

## Reversed-ribbon protection

R2 to R6 (2.2 kΩ) and D1 (SRV05-4) keep a ribbon with one plug crimped on backwards from burning out the light kit or
encoder. R2 and R3 are 1206 because they then carry the motor voltage. **Don't replace them with links.** The
reasoning and numbers are in the [lifter README](../lifter/README.md#reversed-ribbon).

A light kit input reads 0.53 V when on (with an assumed 20 kΩ pull-up in the light kit). Check it on the real one.

## Hall sensor input

```
J3.1 5V ----+---- 5V
           C1 100nF
J3.2 GND ---+---- GND
J3.3 SIG ---- R1 330Ω ----+---- RTR_LIMIT (ribbon) ---- pull-up to 3.3 V on the lifter board
                         C2 10nF
                          |
                         GND
```

- **The sensor must be open-drain.** A push-pull 5 V output would put 5 V on the MCU pin.
- **No pull-up on this board.** Only 5 V is available here, and the signal goes to a 3.3 V pin.
- **Suggested sensor:** TI DRV5033AJ in TO-92 (DRV5033AJQLPGM), 2.5 to 38 V supply, 3.6 mA max. It
  responds to either magnet pole, so the magnet can't be fitted backwards. It pulls the line low near
  the magnet, like a switch to GND. It operates at 3 to 12 mT (6.9 mT typical).
- **Fit a 100 nF capacitor at the sensor's leads.** TI requires at least 10 nF as close to the sensor as
  possible. C1 is at the connector and doesn't replace it.
- **A plain switch still works** between J3.2 and J3.3.

Simulated at the MCU pin with 4.7 kΩ to 80 kΩ pull-ups (`scripts/spice/hall_input.py`):

| Check | Result | Limit |
|---|---|---|
| Highest level while active, with crosstalk | 0.305 V (4.7 kΩ) | below 0.825 V (ESP32 VIL, 0.25 × VDD) |
| Lowest level while idle, with crosstalk | 3.262 V | above 2.475 V (VIH) |
| Time to go high after release | 0.14 ms at 10 kΩ, 1.1 ms at 80 kΩ | 2 ms (our target) |

Crosstalk is 12 V motor PWM edges through an assumed 50 pF of ribbon coupling. Without C2 the low and
idle checks fail. The 80 kΩ case is an assumed worst case for the ESP32's internal pull-up: its
datasheet gives only 45 kΩ typical.

## Parts (stock checked 2026-12-29)

| Ref | Part | Stock |
|---|---|---|
| J1 | TE 1761607-3 | Mouser 352, DigiKey 92, about $7. LCSC 0 |
| J2 | Würth 61301221021 | Mouser 1,468, DigiKey 3,686. Alternative: XFCN PZ254R-12-12P (LCSC C492434) |
| J3 | JST S3B-XH-A(LF)(SN) | LCSC 50,070, JLCPCB 57,710. Mouser 0, more due 2027-01-26 |
| C1, C2, R1 | 0603 passives | In stock at JLCPCB. C2 is an Extended part, C1 and R1 are Basic |
| D1 | onsemi SRV05-4MR6T1G | Mouser 131, DigiKey 52,500, JLCPCB 1 (C604719). See below |
| R2, R3 | UNI-ROYAL 1206W4F2201T5E | Mouser 25,000, LCSC 76,400, JLCPCB 133,445 |
| R4, R5, R6 | UNI-ROYAL 0603WAF2201T5E | LCSC 1,200,000. JLCPCB Basic |
| Sensor (off-board) | DRV5033AJQLPGM | Mouser 2,996, DigiKey 3,464, LCSC 4,525 |

**D1 at JLCPCB:** C2901302 has the same part number but is made by TECH PUBLIC, not onsemi. Only 1 of onsemi's was in
stock. For JLCPCB assembly, send onsemi's in, or approve a substitute after checking its datasheet. Semtech's
SRV05-4.TCT (C13612, 77,011 in stock) is a candidate, but we haven't checked its datasheet.

## Layout

| Layer | Use |
|---|---|
| Top | Parts, GND pour, MOT2 pour |
| Inner 1 | 5V pour |
| Inner 2 | Encoder, light kit and Hall signals, GND pour |
| Bottom | GND pour, MOT1 pour, RTR_LIMIT |

The inner 2 paths for the encoder and most of the light kit lines are adapted from Greg Hulette's
[PeriscopeLifter](https://github.com/greghulette/PeriscopeLifter) rotary board. They start after our protection resistors.

- **Keep signals and 5V off the outer layers under the screw heads.** Only GND is there, so a metal screw that wears
  through the solder mask can't short anything. Greg's top layer is 5V, so don't copy that.
- **The motor pours stay on the outer layers.** They are 1.6 mm or wider. Greg's 0.5 mm inner tracks are thin for a motor
  that draws up to 5 A when stalled.

## Review for v1.0 (2026-12-29)

| Check | Result |
|---|---|
| `stackup check --locked`, PCB sync, DRC | No findings, in sync, 0 violations, 0 unconnected |
| Simulations | All limits met (`hall_input.py`, `reversed_ribbon.py`) |
| J1 against TE's drawing | Pitch, pin 1 and housing match. Our holes are 1.0 mm and TE asks for 0.89 ±0.08 mm. The pins are 0.79 mm at most, so they fit and solder normally |
| J3 against JST's drawing | Pitch, pin 1 and holes match (0.95 mm, JST allows 0.9 to 1.0 mm) |
| D1 against onsemi's datasheet | Pin numbers match. onsemi says its TSOP-6 fits a SOT-23-6 footprint |
| J2 | KiCad's standard 2.54 mm header footprint with 1.0 mm holes. Würth's drawing couldn't be downloaded, so it isn't checked against that |
| Motor pours at 5 A (stalled) | About 24 °C rise at the 1.65 mm neck, by the IPC-2221 formula. J1's 1 A contacts are the weak point, not the board |
| Fiducials and test points | None. The finest pitch is 0.95 mm, and every net can be probed at a connector or a resistor |

## Production files

Upload one set, for whichever fab makes the board:

| Fab | File | Use |
|---|---|---|
| PCBWay | [`rotary.kicad_pcb.zip`](rotary.kicad_pcb.zip) | The whole order in one file: Gerbers, drills, netlist, BOM and positions |
| JLCPCB | `production/jlcpcb/rotary_1_0.zip` | Gerbers and drills |
| JLCPCB | `production/jlcpcb/rotary_1_0_bom.csv`, `rotary_1_0_positions.csv` | Assembly BOM and placement file, with parts turned to match JLCPCB's library |
| Any other | `production/gerbers/rotary-gerbers.zip` | Gerbers, drills, the job file and an IPC-D-356 netlist |
| Any other | `production/bom/rotary-bom-assembly.csv`, `production/placement/rotary-pos.csv` | BOM and placement for the 9 parts the assembler fits |

`production/bom/rotary-bom.csv` is the full purchasing BOM. `production/misc/` (STEP model and DRC report) stays local.

**Order settings:** 87.35 x 67.4 mm, 4 layers, 1.6 mm, 1 oz outer and 0.5 oz inner copper, ENIG, blue solder mask, white
silkscreen, tented vias, assembly on the top only. The outline is curved and has no fiducials, so ask the assembler to
add rails with fiducials.

**Fitted by hand:** J1, J2 and J3. **Check in the placement preview:** pin 1 on D1. At JLCPCB, see the note on D1's
stock [above](#parts-stock-checked-2026-12-29).

Regenerate everything after any board or KDL change, with KiCad 10 and both fabs' plugins installed:

```sh
python3 scripts/pcb/export_production.py rotary
```

It never changes the board. It stops if DRC finds an error, or if the BOMs and placement files don't list the same parts.

## Open items

- [x] **Ribbon cable:** the original lifter, the cable and the installed rotary board (Greg's version 1.0) all match this
      design (photos, 2026-12-29). The same edge wire is at the ENB end of both connectors, so lifter pin n reaches J1 pin 11-n.
- [ ] **Ribbon label:** the back of the board says "Same edge wire at ENB on both boards". Print the same on the lifter
      board. Don't name a color: ribbon cables vary.
- [ ] **Stock lifter pull-up:** find out whether the current ESP32 lifter board has a pull-up on
      RTR_LIMIT, and to what voltage. The firmware turns on the internal one.
- [x] **J1 fit:** the footprint is now drawn from TE's drawing (`PCB/datasheets/TE-1761607.pdf`). The holes are where
      they were, but the housing is 20.3 mm wide, not 32 mm. Its 3D model is built from the
      same drawing by `scripts/pcb/ribbon_header_model.py`.
- [ ] **J1 current:** TE rates it at 1 A per contact, and each motor lead uses one contact. Pololu
      lists the 12 V rotary motor (#4847) at 0.3 A with no load and 5.0 A stalled. Measure the running current.
- [ ] **J3 clearance:** its front edge crosses the board edge. Check the plug clears the printed mount.
- [x] **Place the new parts:** R2 to R5 sit right below J1, so a reversed ribbon's motor voltage stops at R2 and R3. D1 is
      just below them. R6 is at the top of the ring, on the way to J2.
- [x] **Routing:** 4 layers, like Greg's board. See [Layout](#layout).
- [x] **Silkscreen:** title, version, date, credits and pin labels are on. Update the version and date for each order.
- [ ] **Bench:** set the firmware's rotary limit polarity, measure the magnet's trigger width, and check
      that homing repeats in both directions with the motor running.

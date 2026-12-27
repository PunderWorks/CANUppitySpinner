# Rotary board

Carries the ribbon from the lifter board to the rotary motor, encoder, light kit and home sensor. It
uses the same pinouts, outline and connector positions as Greg Hulette's Uppity Spinner rotary board.
The change is J3: a 3-pin Hall sensor connector in place of the 2-pin limit switch header.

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

**J3 Hall sensor** (JST-XH, mates with XHP-3): 1 = 5V, 2 = GND, 3 = signal. This is the lead order of
a TO-92 DRV5033.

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

## Parts (stock checked 2026-12-27)

| Ref | Part | Stock |
|---|---|---|
| J1 | TE 1761607-3 | Mouser 352, DigiKey 92, about $7. LCSC 0 |
| J2 | Würth 61301221021 | Mouser 1,481, DigiKey 3,717. Alternative: XFCN PZ254R-12-12P (LCSC C492434) |
| J3 | JST S3B-XH-A(LF)(SN) | LCSC 49,880. Mouser 0, more due 2027-01-26 |
| C1, C2, R1 | 0603 passives | In stock at JLCPCB. C2 is an Extended part, C1 and R1 are Basic |
| Sensor (off-board) | DRV5033AJQLPGM | Mouser 2,996, DigiKey 3,464, LCSC 4,525 |

## Open items

- [ ] **Ribbon pinout:** check the real cable and lifter board with a meter. Mimir's 2021 boards changed
      the pin order from the older ones.
- [ ] **Stock lifter pull-up:** find out whether the current ESP32 lifter board has a pull-up on
      RTR_LIMIT, and to what voltage. The firmware turns on the internal one.
- [ ] **J1 fit:** the hole pattern matches the original board, but the KiCad footprint hasn't been
      checked against TE's drawing (the download was refused). J1 has no 3D model.
- [ ] **J1 current:** TE rates it at 1 A per contact, and each motor lead uses one contact. Compare
      with the rotary motor's running and stall current.
- [ ] **J3 clearance:** its front edge crosses the board edge. Check the plug clears the printed mount.
- [ ] **Layout:** route it, add ground pours, labels and logo. It was created as a 2-layer board; the
      original has 4.
- [ ] **Bench:** set the firmware's rotary limit polarity, measure the magnet's trigger width, and check
      that homing repeats in both directions with the motor running.

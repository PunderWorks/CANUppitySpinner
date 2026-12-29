#!/usr/bin/env python3
"""SPICE checks for the lifter board's encoder and limit inputs, status LED data and driver logic levels.

    python3 scripts/spice/lifter_inputs.py             # exit 1 on any failure
    python3 scripts/spice/lifter_inputs.py --no-cap    # show what the 1 nF capacitors do

Values mirror PCB/lifter/stackup/board.kdl. Cable coupling (50 pF to a motor wire) and the encoder's
output (0 to 10 kΩ pull-up of its own, 200 Ω when low) are assumptions; Pololu gives only "0 V to Vcc".
"""
import argparse
import sys

from ngspice_harness import NgSpice, first_above, report
from spice_lib import corners, run_matrix

# Encoder buffer, SN74LVC2G17 at 3 V (SCES381O section 5.5)
VT_NEG_MIN, VT_POS_MAX = 0.8, 2.0
# ESP32-S3 inputs and outputs, as fractions of VDD (datasheet, DC characteristics)
VDD_MIN, VDD_MAX = 3.3 * 0.985, 3.3 * 1.015
# TB9051FTG (table 10.1): VIH 1.75 V, VIL 0.75 V, input pull-down from 100 µA at 5 V
VIH_DRV, VIL_DRV, RPD_MIN = 1.75, 0.75, 5 / 100e-6
PWM = "PULSE(0 12 0.2m 100n 100n 0.25m 0.5m)"  # 12 V motor edges next to the signal wire


def encoder(level, pullup, cap, series="0.001", own="100Meg"):
    drive = "Venc ctl 0 1" if level == "low" else "Venc ctl 0 0"
    c = "C1 pin 0 1n" if cap else "* C1 removed"
    return f"""* encoder input
.model SWE SW(Ron=200 Roff=100Meg Vt=0.5 Vh=0.1)
V5 v5 0 4.75
Rpu v5 line {pullup}
R1 line pin 1k
{c}
Cin pin 0 5p
Rser line enc {series}
Rown v5 enc {own}
S1 enc 0 ctl 0 SWE
{drive}
Vmot mot 0 {PWM}
Cc mot line 50p
.tran 50n 1.5m
.end
"""


def edge(cap):
    c = "C1 pin 0 1n" if cap else "* C1 removed"
    return f"""* fastest encoder channel: 16 pulses per turn at 10,000 rpm = 2.7 kHz, 188 us per half cycle
.model SWE SW(Ron=200 Roff=100Meg Vt=0.5 Vh=0.1)
V5 v5 0 4.75
Rpu v5 line 10k
R1 line pin 1k
{c}
S1 line 0 ctl 0 SWE
Venc ctl 0 PWL(0 1 100u 1 100.1u 0 1 0)
.tran 100n 400u
.end
"""


def limit():
    return f"""* limit switch closing
.model SWL SW(Ron=1 Roff=100Meg Vt=0.5 Vh=0.1)
V3 v3 0 {VDD_MIN}
Rpu v3 line 10k
R1 line pin 1k
C1 pin 0 100n
S1 line 0 ctl 0 SWL
Vc ctl 0 PWL(0 1 1m 1 1.001m 0 1 0)
.tran 2u 8m
.end
"""


def led(vsys, high):
    """One data pulse, `high` seconds long, through Q_LED to the status LED. The BSS138 is generic, with the
    datasheet's highest threshold (1.5 V); 60 pF is its output capacitance plus the track and the LED."""
    return f"""* status LED level shifter
.model MB NMOS(LEVEL=1 VTO=1.5 KP=0.15 LAMBDA=0.01 CGSO=0 CGDO=0)
.model DB D(IS=1e-12 RS=0.5)
Vs vsys 0 {vsys}
Vg g 0 {VDD_MIN}
Vm mcu 0 PULSE(0 {VDD_MIN} 1u 5n 5n {high} 1)
Rm mcu s 40
M1 d g s s MB L=1u W=1u
Db s d DB
Rpu vsys d 1k
Cd d 0 60p
R1 d din 220
Cl din 0 10p
.tran 1n 4u
.end
"""


def dc_checks():
    """Resistor-divider levels at their worst corners."""
    rows = []

    def add(name, ok, detail):
        rows.append((ok, name, detail))
    lo = VDD_MIN - 5e-6 * 10.1e3    # DIAG leakage, 5 µA max (table 10.8), through the 10 kΩ pull-up
    add("DIAG lowest high", lo > 0.75 * VDD_MIN, f"{lo:.2f} V, VIH {0.75 * VDD_MIN:.2f} V")
    vh = 0.8 * VDD_MIN * RPD_MIN / (RPD_MIN + 4700)
    add("driver input high", vh > VIH_DRV, f"{vh:.2f} V, VIH {VIH_DRV} V")
    vl = 0.1 * VDD_MAX
    add("driver input low", vl < VIL_DRV, f"{vl:.2f} V, VIL {VIL_DRV} V")
    ma = 6 * VDD_MAX / 4700 * 1e3
    add("into unpowered drivers", ma < 5, f"{ma:.1f} mA at most, all six inputs together")
    # 5 V regulator, AP64500: VFB 0.792 to 0.808 V, 1 % divider, 3.3 µH ±20 % at 450 kHz, 17 V in
    top, bot = 115.0, 22.1
    vmin = 0.792 * (1 + top * 0.99 / (bot * 1.01))
    vmax = 0.808 * (1 + top * 1.01 / (bot * 0.99))
    add("5 V rail", 4.75 < vmin and vmax < 5.25, f"{vmin:.2f} to {vmax:.2f} V, drivers need 4.5 to 5.5 V")
    ripple = 5 * (17 - 5) / (17 * 3.3e-6 * 0.8 * 450e3)
    add("inductor peak at 5 A", 5 + ripple / 2 < 6.8, f"{5 + ripple / 2:.1f} A, chip limit 6.8 A min, saturation 12 A")
    # Loss at the chip: conduction with hot MOSFETs (x1.5), plus 40 ns of switching overlap
    def rise(amps, vin=12):
        d = 5 / vin
        return 45 * (amps ** 2 * 1.5 * (d * 0.045 + (1 - d) * 0.020) + 0.5 * vin * amps * 40e-9 * 500e3)
    add("regulator at 4 A, 40 C air", 40 + rise(4) < 125, f"{40 + rise(4):.0f} C junction, limit 125 C (5 A: {40 + rise(5):.0f} C)")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-cap", action="store_true")
    cap = not parser.parse_args().no_cap
    sim = NgSpice()
    rows = []
    # Our 10 kΩ pull-up alone, or in parallel with 10 kΩ in the encoder
    pulls = ("10k", "5k")

    def low(tr, c):
        v = max(tr["pin"])
        return v < VT_NEG_MIN, f"max {v:.3f} V while low, VT- {VT_NEG_MIN} V"
    rows += run_matrix(sim, "encoder low", lambda pullup: encoder("low", pullup, cap),
                       corners(pullup=pulls), ["pin"], low)

    def high(tr, c):
        v = min(tr["pin"])
        return v > VT_POS_MAX, f"min {v:.3f} V while high, VT+ {VT_POS_MAX} V"
    rows += run_matrix(sim, "encoder high", lambda pullup: encoder("high", pullup, cap),
                       corners(pullup=pulls), ["pin"], high)

    # Rotary: 47 kΩ pull-up here, 2.2 kΩ in series on the rotary board, and `own` in the encoder beyond it
    for level, check in (("low", low), ("high", high)):
        rows += run_matrix(sim, f"rotary encoder {level}",
                           lambda own, a=level: encoder(a, "47k", cap, "2.2k", own),
                           corners(own=("100Meg", "10k")), ["pin"], check)

    def rise(tr, c):
        t = first_above(tr.time, tr["pin"], VT_POS_MAX, after=100e-6)
        us = (t - 100e-6) * 1e6 if t else 1e9
        return us < 47, f"{us:.1f} us to VT+, limit 47 us (a quarter of the fastest half cycle)"
    rows += run_matrix(sim, "encoder rise", lambda x: edge(cap), corners(x=("fastest",)), ["pin"], rise)

    def release(tr, c):
        t = first_above(tr.time, tr["pin"], 0.75 * VDD_MIN, after=1e-3)
        ms = (t - 1e-3) * 1e3 if t else 1e9
        return ms < 5, f"{ms:.2f} ms to VIH after release, limit 5 ms"
    rows += run_matrix(sim, "limit release", lambda x: limit(), corners(x=("only",)), ["pin"], release)

    # LED: T0H 0.3 +-0.15 us, T1H 0.9 +-0.15 us; VIH 3.4 V and VIL 1.6 V at 5 V, scaled to VDD
    def pulse(tr, c):
        vih, vil = 0.68 * float(c["vsys"]), 0.32 * float(c["vsys"])
        sent = float(c["high"])
        up = first_above(tr.time, tr["din"], vih, after=0.9e-6)
        down = next((t for t, v in zip(tr.time, tr["din"]) if up and t > up + 50e-9 and v < vil), None)
        got = down - up if up and down else 0
        low = tr["din"][-1]
        ok = abs(got - sent) < 0.1e-6 and low < vil and max(tr["din"]) > vih + 0.3
        return ok, f"{got * 1e9:.0f} ns wide, sent {sent * 1e9:.0f}; {low:.2f} to {max(tr['din']):.2f} V, VIL {vil:.2f} VIH {vih:.2f}"
    rows += run_matrix(sim, "status LED pulse", led, corners(vsys=("3.85", "5.25"), high=("0.3e-6", "0.9e-6")),
                       ["din"], pulse)
    status = report(rows)
    dc = dc_checks()
    for ok, name, detail in dc:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    return status or int(not all(ok for ok, _, _ in dc))


if __name__ == "__main__":
    sys.exit(main())

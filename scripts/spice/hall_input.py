#!/usr/bin/env python3
"""SPICE checks for the rotary board's Hall sensor input, seen at the lifter board's MCU pin.

    python3 scripts/spice/hall_input.py             # exit 1 on any failure
    python3 scripts/spice/hall_input.py --no-cap    # show what C2 is doing

R1 and C2 mirror PCB/rotary/stackup/board.kdl. The sensor is a switch with the DRV5033's maximum
on-resistance. Ribbon coupling (50 pF) and the internal pull-up range are assumptions: the ESP32
datasheet gives only 45 kΩ typical.
"""
import argparse
import sys

from ngspice_harness import NgSpice, first_above, report
from spice_lib import corners, peak, run_matrix, switch_model

R1, C2 = "330", "10n"
RON_MAX = 50              # DRV5033 rDS(on) max, 125 °C (SLIS152G section 6.5)
VDD = 3.3
VIL = 0.25 * VDD          # ESP32 datasheet, DC characteristics (p. 52)
VIH = 0.75 * VDD
MAX_RELEASE_MS = 2.0      # sensor released to a valid high
PULLUPS = ("4.7k", "10k", "45k", "80k")   # external options, then internal typical and high


def netlist(pullup, switch, aggressor="0", cap=True, tstop="10m"):
    c2 = f"C2 line 0 {C2}" if cap else "* C2 removed"
    return f"""* hall input
.model SWH SW(Ron={RON_MAX} Roff=100Meg Vt=0.5 Vh=0.1)
Vdd vdd 0 {VDD}
Rpu vdd line {pullup}
R1 sig line {R1}
{c2}
Cpin line 0 50p
Shall sig 0 ctl 0 SWH
Vctl ctl 0 {switch}
Vmot mot 0 {aggressor}
Ccouple mot line 50p
.tran 1u {tstop}
.end
"""


PWM = "PULSE(0 12 1m 100n 100n 25u 50u)"  # 12 V motor PWM edges on a neighbouring ribbon wire


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-cap", action="store_true")
    cap = not parser.parse_args().no_cap
    sim = NgSpice()
    rows = []

    def low(tr, c):
        v = peak([t for t in tr.time if t > 5e-4], [v for t, v in zip(tr.time, tr["line"]) if t > 5e-4])
        return v < VIL, f"max {v:.3f} V while active, VIL {VIL:.3f} V"
    rows += run_matrix(sim, "low", lambda pullup: netlist(pullup, "1", PWM, cap, "3m"),
                       corners(pullup=PULLUPS), ["line"], low)

    def release(tr, c):
        t = first_above(tr.time, tr["line"], VIH, after=1e-3)
        if t is None:
            return False, "never reached VIH"
        ms = (t - 1e-3) * 1e3
        return ms <= MAX_RELEASE_MS, f"high {ms:.3f} ms after release"
    rows += run_matrix(sim, "release",
                       lambda pullup: netlist(pullup, "PWL(0 1 1m 1 1.001m 0 1 0)", "0", cap),
                       corners(pullup=PULLUPS), ["line"], release)

    def idle(tr, c):
        v = min(tr["line"])
        return v > VIH, f"min {v:.3f} V while idle, VIH {VIH:.3f} V"
    rows += run_matrix(sim, "idle", lambda pullup: netlist(pullup, "0", PWM, cap, "3m"),
                       corners(pullup=PULLUPS), ["line"], idle)
    return report(rows)


if __name__ == "__main__":
    sys.exit(main())

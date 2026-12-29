#!/usr/bin/env python3
"""SPICE checks for the lifter board's 12 V reverse-polarity switch (Q_REV, D_REV, R_REV).

    python3 scripts/spice/lifter_power.py             # exit 1 on any failure
    python3 scripts/spice/lifter_power.py --no-fet    # show a reversed supply with Q_REV bypassed

The MOSFET is a generic Level-1 model fitted to the DMP4015SK3's worst-case threshold and on-resistance,
with its body diode. Without the zener the gate would see the whole surge.
"""
import argparse
import sys

from ngspice_harness import NgSpice, report
from spice_lib import corners, pmos, run_matrix

VDS_MAX, VGS_MAX = 40, 25     # DMP4015SK3 absolute maximums (p. 2)
VTH = 2.5                     # VGS(th), largest magnitude
KP = 13                       # gives 12 mΩ or more at VGS -9 V, against 15 mΩ max at -4.5 V


def netlist(vin, load, fet=True):
    switch = "M1 in gate out out PM W=1u L=1u\nDbody in out DB" if fet else "R1 in out 1m"
    return f"""* reverse-polarity switch
{pmos("PM", VTH, kp=KP)}
.model DB D(IS=1e-9 N=1.0 RS=0.01 BV=45)
.model DZ D(IS=1e-14 N=1.0 RS=10 BV=12.7 IBV=5m)
Vin in 0 PWL(0 0 1m 0 1.1m {vin})
{switch}
Dz gate out DZ
Rg gate 0 100k
Rload out 0 {load}
.tran 20u 10m
.end
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-fet", action="store_true")
    fet = not parser.parse_args().no_fet
    sim = NgSpice()
    nodes = ["in", "out", "gate"]
    rows = []

    def reverse(tr, c):
        out, vds = min(tr["out"]), max(abs(a - b) for a, b in zip(tr["in"], tr["out"]))
        return out > -0.3 and vds < VDS_MAX, f"board sees {out:.3f} V, VDS {vds:.1f} V of {VDS_MAX} V"
    rows += run_matrix(sim, "reversed", lambda vin: netlist(vin, "1k", fet),
                       corners(vin=("-12", "-17", "-29.2")), nodes, reverse)

    def forward(tr, c):
        drop = tr["in"][-1] - tr["out"][-1]
        amps = tr["out"][-1] / float(c["load"])
        return drop < 0.3, f"{drop * 1e3:.0f} mV drop at {amps:.1f} A, {drop * amps:.2f} W"
    rows += run_matrix(sim, "running", lambda vin, load: netlist(vin, load, fet),
                       corners(vin=("9", "12", "17"), load=("1.6", "1.2")), nodes, forward)

    def surge(tr, c):
        vgs = max(b - a for a, b in zip(tr["gate"], tr["out"]))
        return vgs < VGS_MAX, f"VGS {vgs:.1f} V of {VGS_MAX} V"
    rows += run_matrix(sim, "surge", lambda vin: netlist(vin, "10", fet),
                       corners(vin=("29.2",)), nodes, surge)
    return report(rows)


if __name__ == "__main__":
    sys.exit(main())

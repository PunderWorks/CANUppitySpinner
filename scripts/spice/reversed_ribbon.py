#!/usr/bin/env python3
"""What a ribbon with one plug crimped on backwards does, and that normal use still works.

    python3 scripts/spice/reversed_ribbon.py               # exit 1 on any failure
    python3 scripts/spice/reversed_ribbon.py --unprotected # the original rotary board's straight wires

Lifter lines (l1 to l10) are numbered here by the rotary pin they should reach, not by the lifter
connector's own pins. A backwards 2x5 plug joins line n to rotary pin 11-n. The lifter board is ours (or an original with
similar pull-ups), the rotary board is PCB/rotary/stackup/board.kdl. The light kit and encoder are stand-ins:
logic inputs with clamp diodes and 20 kΩ pull-ups, and an open-collector output with 10 kΩ pull-up.
Their real circuits are unknown, so treat the currents as estimates.
"""
import argparse
import sys

from ngspice_harness import NgSpice, first_above, report
from spice_lib import corners, run_matrix

RS = 2200                 # series resistor in each logic line on the rotary board
P_HOT, P_MAX = 0.25, 0.1   # R2 and R3 are 1206, the rest 0603
I_MAX = 10e-3             # into any light kit or encoder pin (our limit; logic parts usually allow about 20 mA)
RAIL_MAX = 6.0            # light kit supply, absolute maximum of common 5 V logic
IC_MAX = 6.5              # lifter's 5 V tolerant logic, absolute maximum
VT_NEG, VT_POS = 0.8, 2.0 # SN74LVC2G17 on the lifter


def netlist(reverse, m1, m2, lk="z", enc="1", load="1k", protected=True, enc_ctl=None, tstop="4m"):
    wire = lambda n: f"r{11 - n if reverse else n}"
    rs = RS if protected else 0.01
    drive = "\n".join(f"Rd{n} l{n} 0 25" for n in (2, 4, 6)) if lk == "0" else "* light lines released"
    clamps = "\n".join(f"Du{s} {s} v5r DC\nDl{s} gr {s} DC" for s in ("enb", "ena", "lkc", "lkb")) if protected else ""
    zener = "Dz gr v5r DZ" if protected else ""
    lifter = "\n".join(f"DU{n} l{n} l7 DC\nDL{n} 0 l{n} DC" for n in range(1, 7)) if protected else ""
    links = "\n".join(f"Rw{n} l{n} {wire(n)} 0.1" for n in range(1, 11))
    ctl = enc_ctl or f"DC {0 if enc == '1' else 1}"
    return f"""* ribbon
.model DC D(IS=1e-14 N=1 RS=5)
.model DZ D(IS=1e-14 N=1 RS=1 BV=6.5 IBV=1m)
.model SW1 SW(Ron=100 Roff=100Meg Vt=0.5 Vh=0.1)
* lifter board
V5 l7 0 5.2
V33 v33 0 3.3
Rgnd l8 0 0.01
Rp1 l7 l1 47k
Rf1 l1 f1 1k
Cf1 f1 0 1n
Rp3 l7 l3 47k
Rf3 l3 f3 1k
Cf3 f3 0 1n
Rp2 v33 l2 4.7k
Rp4 v33 l4 4.7k
Rp6 v33 l6 4.7k
Rp5 v33 l5 4.7k
{lifter}
{drive}
VM2 l9 0 PWL(0 0 0.5m 0 0.501m {m2})
VM1 l10 0 PWL(0 0 0.5m 0 0.501m {m1})
{links}
* rotary board. r7 is its 5 V and r8 its ground, wherever they end up
Rv5 r7 v5r 0.001
Rgr r8 gr 0.001
R1 r1 enb {rs}
R2 r2 lkc {rs}
R3 r3 ena {rs}
R4 r4 lkb {rs}
R6 r6 lka {rs}
{clamps}
{zener}
C1 v5r gr 100n
R5 r5 hall 330
C2 r5 gr 10n
Dhall gr hall DC
Rmot r9 r10 2.4
* encoder: open-collector outputs
Rea v5r ena 10k
Reb v5r enb 10k
Dea gr ena DC
Deb gr enb DC
Venc ec 0 {ctl}
Sea ena gr ec 0 SW1
Seb enb gr ec 0 SW1
Renc v5r gr 1k
* light kit: 1 ohm senses its input currents
{chr(10).join(f"Rs{s} lk{s} k{s} 1{chr(10)}Dk{s} k{s} v5r DC{chr(10)}Dg{s} gr k{s} DC{chr(10)}Rk{s} v5r k{s} 20k" for s in "abc")}
Rload v5r gr {load}
.tran 2u {tstop}
.end
"""


NODES = ["r1", "enb", "r2", "lkc", "r3", "ena", "r4", "lkb", "r6", "lka", "v5r", "gr",
         "ka", "kb", "kc", "f1", "f3", "l2", "l4", "l5", "l6"]

LIFTER = ("f1", "f3", "l2", "l4", "l5", "l6")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unprotected", action="store_true")
    prot = not parser.parse_args().unprotected
    sim = NgSpice()
    rows = []
    span = lambda tr, a, b: max(abs(x - y) for x, y in zip(tr[a], tr[b]))

    def backwards(tr, c):
        kit = max(span(tr, "lk" + s, "k" + s) for s in "abc")
        rail = max(a - b for a, b in zip(tr["v5r"], tr["gr"]))
        ok = kit < I_MAX and rail < RAIL_MAX and max(max(tr[n]) for n in LIFTER) < IC_MAX
        text = f"light kit pin {kit * 1e3:.1f} mA, its supply {rail:.1f} V, lifter logic {max(max(tr[n]) for n in LIFTER):.1f} V"
        if prot:
            power = lambda *pairs: max(span(tr, a, b) ** 2 / RS for a, b in pairs)
            hot = power(("r1", "enb"), ("r2", "lkc"))
            rest = power(("r3", "ena"), ("r4", "lkb"), ("r6", "lka"))
            ok = ok and hot < P_HOT / 1.5 and rest < P_MAX / 1.5
            text += f", resistors {hot * 1e3:.0f} and {rest * 1e3:.0f} mW"
        return ok, text
    volts = (("12", "0"), ("0", "12"), ("17", "0"), ("0", "17"), ("0", "0"))
    for m1, m2 in volts:
        rows += run_matrix(sim, f"reversed M1={m1} M2={m2}",
                           lambda lk, enc, load, a=m1, b=m2: netlist(True, a, b, lk, enc, load, prot),
                           corners(lk=("z", "0"), enc=("1", "0"), load=("150", "10k")), NODES, backwards)

    def normal(tr, c):
        gr = tr["gr"][-1]
        lit = max(tr[k][-1] - gr for k in ("ka", "kb", "kc"))
        f = tr["f1"][-1]
        good = f < VT_NEG if c["enc"] == "0" else f > VT_POS
        light_ok = lit < 1.0 if c["lk"] == "0" else lit > 3.0
        return good and light_ok, f"encoder {f:.2f} V at the lifter, light inputs {lit:.2f} V"
    rows += run_matrix(sim, "normal", lambda lk, enc: netlist(False, "12", "0", lk, enc, "150", prot),
                       corners(lk=("z", "0"), enc=("1", "0")), NODES, normal)

    def rise(tr, c):
        t = first_above(tr.time, tr["f1"], VT_POS, after=1e-3)
        us = (t - 1e-3) * 1e6 if t else 1e9
        return us < 62, f"{us:.1f} us, limit 62 us (a quarter of a half cycle at 2 kHz)"
    rows += run_matrix(sim, "encoder rise",
                       lambda x: netlist(False, "12", "0", "z", "1", "150", prot,
                                         "PWL(0 1 1m 1 1.0001m 0 9 0)", "1.3m"),
                       corners(x=("48 CPR at 10,000 rpm",)), NODES, rise)
    return report(rows)


if __name__ == "__main__":
    sys.exit(main())

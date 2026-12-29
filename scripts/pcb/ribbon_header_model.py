"""Build the 3D model of the TE 1761607-3 ribbon header: PCB/libraries/CANUppity.3dshapes/TE_1761607-3.step

    uv run --with cadquery scripts/pcb/ribbon_header_model.py

Drawn from TE drawing C-1761607 rev G1 (PCB/datasheets/TE-1761607.pdf). Dimensions the drawing doesn't state were
checked against TE's own CAD model (2026-12-29), which isn't in this repo because its license is TE's. Origin and
axes match the footprint: pin 1 at 0,0, X toward the mating face, Y up the sheet (so pins 3 to 9 are at negative
Y), Z up from the board.
"""
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parents[2] / "PCB/libraries/CANUppity.3dshapes/TE_1761607-3.step"
PITCH, N, POST = 2.54, 5, 0.64
A, B, C = 20.32, 17.60, 12.19           # over the ears, between the ears, between the latch pivots
HEIGHT, EAR_LEN, TAIL = 9.19, 10.26, 2.59
BACK, FRONT = PITCH + 0.77, 12.30       # housing, back to mating face
FLOOR, BOTTOM = 6.05, 0.46              # cavity floor; the housing stands off the board between the ears
CAVITY_Z = (1.60, 8.05)
POST_TIP = 12.10
ROW_Z = (6.10, 6.10 - PITCH)            # upper row goes to the far pins
KEY, KEY_BACK = 5.08, 5.70              # polarizing slot
ARM_W, ARM_END, TIP = 1.45, 13.4, 24.59  # latch arm width, where it widens to its base, and its tip
MID = -PITCH * (N - 1) / 2


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def sides(inner, outer):
    """The Y range between two distances from the middle, on each side."""
    return [sorted((MID + s * inner, MID + s * outer)) for s in (-1, 1)]


def housing():
    body = box(BACK, FRONT, MID - B / 2, MID + B / 2, BOTTOM, HEIGHT)
    for y in sides(B / 2, A / 2):
        ear = box(FRONT - EAR_LEN, FRONT, *y, 0, HEIGHT).cut(box(FRONT - EAR_LEN, BACK, *y, 1.33, 5.80))
        body = body.union(ear)
    body = body.cut(box(FLOOR, FRONT, MID - B / 2, MID + B / 2, *CAVITY_Z))
    for y in sides(C / 2, B / 2):       # latch pockets, open at the top, back and front
        body = body.cut(box(BACK + 1.0, FLOOR + 1.5, *y, 1.40, HEIGHT)).cut(box(BACK, BACK + 1.0, *y, 4.27, HEIGHT))
        body = body.cut(box(FLOOR, FRONT, *y, 9.0, HEIGHT))
    body = body.cut(box(KEY_BACK, FRONT, MID - KEY / 2, MID + KEY / 2, CAVITY_Z[1], HEIGHT))
    return body.cut(cq.Workplane("XZ").polyline([(BACK, BOTTOM), (4.45, BOTTOM), (BACK, 2.45)]).close()
                    .extrude(C / 2, both=True).translate((0, MID, 0)))


def posts():
    out = None
    for row, z in enumerate(ROW_Z):
        x, r = row * PITCH, 1.1 if row else 1.5
        r = min(r, BACK - x)
        path = cq.Workplane("XZ").moveTo(x, -TAIL).lineTo(x, z - r).radiusArc((x + r, z), r).lineTo(BACK + 0.3, z)
        # Sweep once per row and copy: sweeping the same path again gives empty solids
        tail = cq.Workplane("XY", origin=(x, 0, -TAIL)).circle(0.33).sweep(path)
        pin = tail.union(box(BACK, POST_TIP, -POST / 2, POST / 2, z - POST / 2, z + POST / 2))
        for i in range(N):
            p = pin.translate((0, -i * PITCH, 0))
            out = p if out is None else out.union(p)
    return out


def latches():
    arm = [(5.0, 9.02), (16.9, 9.02), (20.6, 8.30), (20.7, 5.0), (21.3, 4.5), (21.9, 4.8), (24.4, 7.6), (TIP, 8.15),
           (24.4, 8.8), (23.7, 9.2), (17.0, 10.42), (7.1, 10.42), (5.0, 9.4)]
    base = [(4.45, 1.70), (5.3, 1.85), (6.03, 3.4), (6.03, 8.1), (7.1, 9.02), (ARM_END, 9.02), (ARM_END, 10.42),
            (7.1, 10.42), (4.5, 9.0), (2.85, 8.75), (4.45, 8.1)]
    out = None
    for pts, inner in ((arm, B / 2 - ARM_W), (base, C / 2 + 0.05)):
        for y0, y1 in sides(inner, B / 2):
            part = cq.Workplane("XZ", origin=(0, y1, 0)).polyline(pts).close().extrude(y1 - y0)
            out = part if out is None else out.union(part)
    return out


asm = cq.Assembly(name="TE_1761607-3")
asm.add(housing(), name="housing", color=cq.Color(0.06, 0.06, 0.07))
asm.add(posts(), name="posts", color=cq.Color(0.83, 0.70, 0.35))
asm.add(latches(), name="latches", color=cq.Color(0.28, 0.27, 0.26))
solids = asm.toCompound().Solids()
assert len(solids) == 1 + 2 * N + 2 and all(q.isValid() and q.Volume() > 1 for q in solids), "bad solid"
OUT.parent.mkdir(exist_ok=True)
asm.export(str(OUT))
bb = asm.toCompound().BoundingBox()
print(f"{OUT.name}: X {bb.xmin:.2f}..{bb.xmax:.2f}  Y {bb.ymin:.2f}..{bb.ymax:.2f}  Z {bb.zmin:.2f}..{bb.zmax:.2f}")

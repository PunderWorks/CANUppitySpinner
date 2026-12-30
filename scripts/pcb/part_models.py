"""Build 3D models for parts that KiCad has no body for, from their datasheet drawings, in PCB/libraries/CANUppity.3dshapes/

    uv run --with cadquery scripts/pcb/part_models.py

- L_Bourns_SRP7050TA.step: PCB/datasheets/SRP7050TA.pdf p. 1
- LED_Inolux_IN-PI22TAT.step: PCB/datasheets/IN-PI22TAT.pdf p. 1-2

Origin and axes match the footprints: centered, X along the pads' long axis, Y up the sheet, Z up from the board.
"""
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parents[2] / "PCB/libraries/CANUppity.3dshapes"


def box(x, y, z, at=(0, 0, 0)):
    """A box centered on X and Y, standing on `at`."""
    return cq.Workplane("XY").box(x, y, z, centered=(True, True, False)).translate(at)


def inductor():
    core, terminal, gap = 6.7, 0.3, 0.1
    body = box(core, 6.6, 4.8 - gap, (0, 0, gap)).edges("|Z").fillet(0.8).faces(">Z").edges().fillet(0.2)
    leads = None
    for side in (-1, 1):
        foot = box(1.8, 3.0, 0.15, (side * (7.3 - 1.8) / 2, 0, 0))
        riser = box(terminal, 3.0, 2.4, (side * (7.3 - terminal) / 2, 0, 0))
        lead = foot.union(riser)
        leads = lead if leads is None else leads.union(lead)
    return "L_Bourns_SRP7050TA", 7.3, 6.6, 4.8, [
        (body.cut(leads), "core", (0.33, 0.31, 0.30)), (leads, "terminals", (0.80, 0.80, 0.78))]


def led():
    # KiCad's land is the datasheet's turned 180 degrees, so the marked corner (pin 2) is at -X, -Y.
    length, width, height, cup = 2.7, 2.4, 1.1, 0.5
    body = box(length, width, height)
    corner = cq.Workplane("XY", origin=(0, 0, height - 0.3)).polyline(
        [(-length / 2, -width / 2), (-length / 2 + 0.25, -width / 2), (-length / 2, -width / 2 + 0.25)]).close().extrude(0.3)
    lens = cq.Workplane("XY", origin=(0, 0, height - cup)).circle(0.85).workplane(offset=cup - 0.05).circle(1.0).loft()
    recess = cq.Workplane("XY", origin=(0, 0, height - cup)).circle(0.85).workplane(offset=cup).circle(1.0).loft()
    pads = None
    for x in (-1, 1):
        for y in (-1, 1):
            pad = box(0.77, 0.40, 0.45, (x * (length / 2 - 0.77 / 2 + 0.02), y * 0.65, 0))
            pads = pad if pads is None else pads.union(pad)
    return "LED_Inolux_IN-PI22TAT", length + 0.04, width, height, [
        (body.cut(corner).cut(recess).cut(pads), "body", (0.92, 0.92, 0.90)),
        (lens, "lens", (0.86, 0.84, 0.62)), (pads, "pads", (0.83, 0.70, 0.35))]


for name, x, y, z, parts in (inductor(), led()):
    asm = cq.Assembly(name=name)
    for shape, label, color in parts:
        asm.add(shape, name=label, color=cq.Color(*color))
    compound = asm.toCompound()
    bb = compound.BoundingBox()
    assert all(s.isValid() and s.Volume() > 0.01 for s in compound.Solids()), f"{name}: bad solid"
    assert all(abs(a - b) < 0.01 for a, b in ((bb.xlen, x), (bb.ylen, y), (bb.zmin, 0), (bb.zmax, z))), f"{name}: wrong size"
    asm.export(str(OUT / f"{name}.step"))
    print(f"{name}.step: {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} mm, {len(compound.Solids())} solids")

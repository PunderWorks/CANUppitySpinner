"""Create PCB/rotary/rotary.kicad_pcb: the outline, holes and starting placement. Doesn't route.

One-time script. Run it with KiCad's Python, then sync, then run it again to place the parts:

    KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
    $KPY scripts/pcb/place_rotary_v1.py
    $KPY <stackup checkout>/kicad-plugin/sync_headless.py PCB/rotary/rotary.kicad_pcb
    $KPY scripts/pcb/place_rotary_v1.py

It refuses to touch a board that has tracks. Dimensions (mm) match the Uppity Spinner rotary board
in greghulette/PeriscopeLifter so this one fits the same printed mount.
"""
import sys
from pathlib import Path

import pcbnew

BOARD = Path(__file__).resolve().parents[2] / "PCB/rotary/rotary.kicad_pcb"

LINES = [((149.375, 67), (149.375, 71)), ((143.875, 67), (143.875, 71)),
         ((190.25, 90), (168.52, 71.96)), ((190.25, 105), (168.52, 123.04)),
         ((103, 90), (124.73, 71.96)), ((103, 105), (124.73, 123.04)),
         ((103, 90), (103, 105)), ((190.25, 90), (190.25, 105))]
ARCS = [((124.73, 71.96), (146.625, 63.849931), (168.52, 71.96)),
        ((168.52, 123.04), (146.625, 131.150069), (124.73, 123.04)),
        ((143.875, 67), (146.625, 65.248057), (149.375, 67)),
        ((149.375, 71), (146.625, 72.751943), (143.875, 71))]
BORE = ((146.625, 97.5), 22.75)
HOLES = {"H1": (127.25, 78), "H2": (166.125, 78), "H3": (127.125, 117), "H4": (166.75, 117)}
# J1 and J2 pin 1 are where the original board has them. J3 is at the original limit header.
PLACEMENT = {
    "J1": (174.85325, 103.5035, 90),
    "J2": (108.32, 99.52, 90),
    "J3": (115.4, 104.6, 0),
    "C1": (110.4, 105.6, 90),
    "R1": (124.4, 109.0, 90),
    "C2": (126.2, 111.4, 90),
}
LIBS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def shape(board, kind):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(kind)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    board.Add(s)
    return s


def create():
    board = pcbnew.NewBoard(str(BOARD))
    for a, b in LINES:
        s = shape(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
    for a, m, b in ARCS:
        shape(board, pcbnew.SHAPE_T_ARC).SetArcGeometry(mm(*a), mm(*m), mm(*b))
    (cx, cy), r = BORE
    s = shape(board, pcbnew.SHAPE_T_CIRCLE)
    s.SetCenter(mm(cx, cy))
    s.SetEnd(mm(cx + r, cy))
    for ref, (x, y) in HOLES.items():
        fp = pcbnew.FootprintLoad(f"{LIBS}/MountingHole.pretty", "MountingHole_3.2mm_M3")
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3"))
        fp.SetReference(ref)
        fp.Reference().SetVisible(False)
        fp.SetPosition(mm(x, y))
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM)
        board.Add(fp)
    pcbnew.SaveBoard(str(BOARD), board)


def place():
    board = pcbnew.LoadBoard(str(BOARD))
    if len(board.GetTracks()):
        sys.exit("the board has tracks: move parts in KiCad instead")
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    if missing := set(PLACEMENT) - set(fps):
        sys.exit(f"sync the board first; missing {sorted(missing)}")
    for ref, (x, y, rot) in PLACEMENT.items():
        fps[ref].SetPosition(mm(x, y))
        fps[ref].SetOrientationDegrees(rot)
    pcbnew.SaveBoard(str(BOARD), board)


if __name__ == "__main__":
    place() if BOARD.exists() else create()

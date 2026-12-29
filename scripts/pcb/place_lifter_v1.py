"""Create PCB/lifter/lifter.kicad_pcb: the outline, screw slots and starting placement. Doesn't route.

One-time script. Run it with KiCad's Python, then sync, then run it again to place the parts:

    KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
    $KPY scripts/pcb/place_lifter_v1.py
    $KPY <stackup checkout>/kicad-plugin/sync_headless.py PCB/lifter/lifter.kicad_pcb
    $KPY scripts/pcb/place_lifter_v1.py

It refuses to touch a board that has tracks. Dimensions (mm) are measured from the original board; see
"Measured on the original" in PCB/lifter/README.md. Coordinates below are from the top left corner, seen from
the front.
"""
import sys
from pathlib import Path

import pcbnew

BOARD = Path(__file__).resolve().parents[2] / "PCB/lifter/lifter.kicad_pcb"
ORIGIN = (100, 60)          # where the top left corner sits on KiCad's sheet
W, H, CORNER = 82.7, 54.5, 1.0
SLOTS = {"H1": 21.9, "H2": 59.65}      # centers from the left edge
SLOT_UP, SLOT_W, SLOT_H = 2.65, 3.2, 4.0  # center above the bottom edge, size
HEAD = 2.9                  # M3 cap head radius plus a little, kept clear of copper and parts

# Stackup name: (x, y, rotation). Everything is on the front.
PLACEMENT = {
    "U_MCU": (21.0, 6.75, 0),
    "J_RIBBON": (36.42, 6.94, 90),
    "J_PWR": (13.4, 40.4, 270),
    "J_5V1": (4.2, 23.5, 270),
    "J_5V2": (4.2, 32.2, 270),
    "J_LMOT": (78.6, 24.15, 0),
    "J_USB": (79.03, 48.8, 90),
    "J_UART1": (60.0, 3.2, 0),
    "J_UART2": (79.4, 3.3, 270),
    "J_LIMIT": (4.2, 3.3, 270),
    "J_CAN1": (36.9, 50.3, 0),
    "J_CAN2": (48.0, 50.3, 0),
    "D_12V": (18.6, 41.9, 270),
    "Q_REV": (25.9, 41.7, 180),
    "D_REV": (35.0, 44.8, 180),
    "R_REV": (35.0, 42.6, 0),
    "U_5V": (26.5, 29.5, 180),
    "C_5V_IN3": (31.0, 31.5, 270),
    "C_5V_IN1": (33.6, 30.7, 270),
    "C_5V_IN2": (37.0, 30.7, 270),
    "C_5V_BST": (26.5, 33.0, 180),
    "L_5V": (18.3, 30.8, 180),
    "C_5V_OUT1": (10.5, 26.5, 180),
    "C_5V_OUT2": (10.5, 29.9, 180),
    "C_5V_OUT3": (10.5, 33.3, 180),
    "R_5V_FB1": (19.2, 25.8, 0),
    "R_5V_FB2": (22.4, 25.8, 0),
    "R_5V_COMP": (25.6, 25.8, 0),
    "C_5V_COMP1": (28.8, 25.8, 0),
    "C_5V_COMP2": (25.6, 24.1, 0),
    "R_5V_RT": (28.9, 24.1, 0),
    "U_RTR": (39.5, 15.3, 90),
    "C_RTR_BULK": (38.5, 24.2, 0),
    "C_RTR_VB1": (44.0, 14.7, 90),
    "C_RTR_VB2": (35.0, 14.7, 90),
    "C_RTR_VCC1": (37.5, 19.75, 0),
    "C_RTR_VCC2": (45.2, 22.6, 0),
    "R_RTR_OCM": (40.9, 19.75, 0),
    "R_RTR_EN": (45.0, 20.75, 0),
    "R_RTR_PWM1": (45.0, 17.5, 0),
    "R_RTR_PWM2": (45.0, 19.1, 0),
    "R_RTR_DIAG": (39.5, 10.5, 0),
    "D_RIBBON2": (43.2, 9.8, 0),
    "D_RIBBON": (47.5, 10.1, 0),
    "U_SENSE": (51.9, 10.1, 0),
    "C_SENSE": (55.7, 9.5, 0),
    "R_RLIM_PU": (55.7, 11.2, 0),
    "U_LKIT": (49.0, 14.2, 0),
    "C_LKIT": (53.4, 13.2, 0),
    "R_LKIT_A_PU": (53.4, 14.9, 0),
    "R_LKIT_B_PU": (53.4, 16.5, 0),
    "R_LKIT_C_PU": (50.0, 16.9, 0),
    "R_LKIT_A_IN": (56.6, 13.2, 0),
    "R_LKIT_B_IN": (56.6, 14.9, 0),
    "R_LKIT_C_IN": (56.6, 16.5, 0),
    "U_RENC": (52.5, 21.2, 0),
    "C_RENC": (56.3, 21.2, 0),
    "R_RENC_A": (48.8, 20.2, 0),
    "C_RENC_A": (48.8, 18.6, 0),
    "R_RENC_B": (48.8, 21.8, 0),
    "C_RENC_B": (48.8, 23.4, 0),
    "R_RENC_APU": (52.0, 24.1, 0),
    "R_RENC_BPU": (55.2, 24.1, 0),
    "U_LIFT": (70.5, 34.9, 0),
    "C_LIFT_BULK": (70.5, 25.6, 0),
    "C_LIFT_VB1": (71.0, 39.4, 0),
    "C_LIFT_VB2": (71.0, 30.4, 0),
    "C_LIFT_VCC1": (66.0, 33.6, 90),
    "C_LIFT_VCC2": (64.1, 33.6, 90),
    "R_LIFT_EN": (65.2, 36.1, 0),
    "R_LIFT_OCM": (65.2, 37.7, 0),
    "R_LIFT_PWM1": (67.3, 39.5, 0),
    "R_LIFT_PWM2": (67.3, 41.1, 0),
    "R_LIFT_DIAG": (75.4, 34.9, 90),
    "U_LENC": (67.5, 18.5, 180),
    "C_LENC": (63.8, 18.5, 180),
    "R_LENC_A": (71.5, 19.5, 180),
    "C_LENC_A": (71.5, 21.1, 180),
    "R_LENC_B": (71.5, 17.5, 180),
    "C_LENC_B": (71.5, 15.9, 180),
    "R_LENC_APU": (74.8, 19.5, 0),
    "R_LENC_BPU": (74.8, 17.5, 0),
    "Q_TX": (60.2, 9.2, 0),
    "Q_RX": (60.2, 12.9, 0),
    "R_TX_VIO": (64.0, 8.4, 0),
    "R_TX_3V3": (64.0, 10.05, 0),
    "R_RX_3V3": (64.0, 11.7, 0),
    "R_RX_VIO": (64.0, 13.35, 0),
    "J_VIO": (67.7, 12.0, 90),
    "U_USB_ESD": (71.5, 47.5, 0),
    "R_CC1": (71.5, 50.4, 0),
    "R_CC2": (71.5, 52.2, 0),
    "C_SHIELD": (78.5, 40.3, 0),
    "R_SHIELD": (78.5, 42.4, 0),
    "D_USB": (64.5, 43.8, 0),
    "U_CAN": (50.5, 43.8, 0),
    "J_TERM": (56.4, 42.1, 0),
    "R_TERM": (59.6, 43.5, 90),
    "F_CAN_GND": (60.6, 47.6, 0),
    "U_CAN/supply/Cvcc": (45.2, 44.4, 180),
    "U_3V3": (55.0, 31.0, 0),
    "D_5V": (45.5, 34.0, 0),
    "C_VSYS": (48.5, 37.0, 0),
    "C_3V3": (47.8, 31.0, 0),
    "SW_RESET": (56.0, 37.45, 0),
    "SW_BOOT": (42.5, 39.3, 0),
    "D_LED": (60.5, 24.5, 0),
    "C_LED": (60.5, 22.2, 0),
    "Q_LED": (60.2, 18.0, 0),
    "R_LED_PU": (59.6, 20.6, 0),
    "R_LED": (62.7, 20.6, 0),
    "C_MCU2": (10.3, 3.3, 90),
    "C_MCU1": (8.25, 3.5, 90),
    "U_MCU/enable/Ren": (10.3, 6.4, 90),
    "U_MCU/enable/Cen": (10.3, 9.5, 90),
    "U_MCU/boot/Rboot": (32.5, 18.5, 0),
    "R_MOTOR_EN": (23.6, 21.4, 0),
    "R_TOP_PU": (8.25, 7.2, 90),
    "R_TOP": (8.25, 10.4, 90),
    "C_TOP": (10.3, 12.6, 90),
    "R_BOT_PU": (8.25, 16.8, 90),
    "R_BOT": (8.25, 13.6, 90),
    "C_BOT": (10.3, 15.7, 90),
    "SH_VIO": (67.7, 12.0, 0),
    "SH_TERM": (56.4, 42.1, 0),
}


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(ORIGIN[0] + x), pcbnew.FromMM(ORIGIN[1] + y))


def size(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def edge(board, kind):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(kind)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    board.Add(s)
    return s


def slot(board, ref, x):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("", "Slot_3.2x4.0mm_M3"))
    fp.SetReference(ref)
    fp.SetValue("M3 slot")
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetPosition(mm(x, H - SLOT_UP))
    fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    pad = pcbnew.PAD(fp)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    pad.SetShape(pcbnew.PAD_SHAPE_OVAL)
    pad.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG)
    pad.SetSize(size(SLOT_W, SLOT_H))
    pad.SetDrillSize(size(SLOT_W, SLOT_H))
    pad.SetLayerSet(pad.UnplatedHoleMask())
    pad.SetPosition(fp.GetPosition())
    fp.Add(pad)
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        c = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE)
        c.SetLayer(layer)
        c.SetWidth(pcbnew.FromMM(0.05))
        c.SetCenter(fp.GetPosition())
        c.SetEnd(fp.GetPosition() + size(HEAD, 0))
        fp.Add(c)
    board.Add(fp)


def create():
    board = pcbnew.NewBoard(str(BOARD))
    board.SetCopperLayerCount(4)
    for layer, name in ((pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "PWR")):
        board.SetLayerName(layer, name)
        board.SetLayerType(layer, pcbnew.LT_POWER)
    r, k = CORNER, CORNER * (1 - 0.5 ** 0.5)
    for a, b in [((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r))]:
        s = edge(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
    for a, m, b in [((0, r), (k, k), (r, 0)), ((W - r, 0), (W - k, k), (W, r)),
                    ((W, H - r), (W - k, H - k), (W - r, H)), ((r, H), (k, H - k), (0, H - r))]:
        edge(board, pcbnew.SHAPE_T_ARC).SetArcGeometry(mm(*a), mm(*m), mm(*b))
    for ref, x in SLOTS.items():
        slot(board, ref, x)
    pcbnew.SaveBoard(str(BOARD), board)


def place():
    board = pcbnew.LoadBoard(str(BOARD))
    if len(board.GetTracks()):
        sys.exit("the board has tracks: move parts in KiCad instead")
    fps = {}
    for fp in board.GetFootprints():
        name = fp.GetFieldText("Stackup Path") if fp.HasField("Stackup Path") else fp.GetReference()
        fps[name] = fp
    missing, extra = set(PLACEMENT) - set(fps), set(fps) - set(PLACEMENT) - set(SLOTS)
    if missing or extra:
        print(f"not on the board: {sorted(missing)}\nnot placed: {sorted(extra)}")
    for name, (x, y, rot) in PLACEMENT.items():
        if name not in fps:
            continue
        fp = fps[name]
        fp.SetPosition(mm(x, y))
        fp.SetOrientationDegrees(rot)
    pcbnew.SaveBoard(str(BOARD), board)


if __name__ == "__main__":
    place() if BOARD.exists() else create()

# 3D models

Bodies for parts that KiCad has no model for. Without a file, KiCad shows no body for that part. The board, DRC and
fab outputs are unaffected.

| File | Part | Source | In git |
|---|---|---|---|
| `TE_1761607-3.step` | Ribbon header | Drawn from TE's drawing by `scripts/pcb/ribbon_header_model.py` | Yes |
| `L_Bourns_SRP7050TA.step` | L1 on the lifter | Drawn from Bourns' datasheet by `scripts/pcb/part_models.py` | Yes |
| `LED_Inolux_IN-PI22TAT.step` | D7 on the lifter | Drawn from Inolux's datasheet by `scripts/pcb/part_models.py` | Yes |
| `TS-1187A-B-A-B.step` | BOOT and RESET buttons on the lifter | SnapEDA (SnapMagic) | No: SnapEDA's terms don't allow redistribution |

**To get the button model:** copy it from another PunderWorks repo, such as WirelessCAN's `PCB/libraries/3dmodels/`. Or
sign in at snapeda.com, search for TS-1187A-B-A-B, download the STEP file and save it here under that name. The footprint
already has the right rotation (-90, 0, 0).

The WAGO model comes from the Stackup library (CC BY-ND 4.0). The sync copies it, and the L1 and D7 models, into
`PCB/lifter/stackup.3dshapes/`.

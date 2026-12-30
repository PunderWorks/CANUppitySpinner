#!/usr/bin/env python3
"""Regenerate one board's production files for a PCBWay or JLCPCB order, in CANtina's layout.

    python3 scripts/pcb/export_production.py rotary

It writes these under PCB/<board>/production/, and checks the result:

- gerbers/    Gerbers (Protel extensions), PTH/NPTH Excellon drills with maps, the Gerber job,
              the IPC-D-356 netlist, and <board>-gerbers.zip (Gerbers, drills, job, .d356).
- bom/        <board>-bom.csv (`stackup bom --locked`, the full purchasing BOM) and
              <board>-bom-assembly.csv (only the parts the assembler fits).
- placement/  <board>-pos.csv (mm, DNP and hand-fitted parts excluded).
- jlcpcb/     The JLCPCB upload set from the Fabrication Toolkit plugin: <archive>.zip, _bom.csv,
              _positions.csv (turned to match JLCPCB's library), _designators.csv, netlist.ipc.
              Options, with the archive name, are in PCB/<board>/fabrication-toolkit-options.json.
- misc/       Local only (ignored by git): the STEP model and the DRC report.

And beside the board, as PCBWay's KiCad plugin does:

- <board>.kicad_pcb.zip  The PCBWay set: Gerbers, drills, netlist, PCBWay_bom.csv and
              PCBWay_positions.csv. The plugin's own packaging code makes it; its upload code is
              never loaded, so nothing leaves this computer.

The assembly files leave out every part Stackup marks Hand or DNP (hand=#true in board.kdl) and
lines with no MPN. The script fails if DRC reports an error or an unconnected pad, or if the
assembly BOM, the placement file and both fabs' BOMs and positions don't all list the same parts,
an assembled part lacks an LCSC number, or a hand-fitted part gets into any of them.

It reads the board and never writes it, so it is safe with the board open in KiCad (it exports
what is saved). Both plugins run on scratch copies with the pours refilled.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOARDS = ("rotary", "lifter")
KICAD_APP = Path("/Applications/KiCad/KiCad.app/Contents")
KICAD_CLI = KICAD_APP / "MacOS" / "kicad-cli"
KICAD_PYTHON = KICAD_APP / "Frameworks/Python.framework/Versions/Current/bin/python3"
TOOLKIT_DIRS = sorted(Path.home().glob("Documents/KiCad/*/3rdparty/plugins"), reverse=True)
TOOLKIT_PKG = "com_github_bennymeg_JLC-Plugin-for-KiCad"
PCBWAY_PKG = "com_github_pcbway_PCBWay-Plug-in-for-Kicad"
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
ASSEMBLY_HEADER = ["Designator", "Quantity", "Value", "Footprint", "Manufacturer", "MPN", "LCSC",
                   "Mouser", "DigiKey"]


class ExportError(Exception):
    pass


# --- Plain logic (unit-tested) -----------------------------------------------------------------

def split_refs(refs: str) -> list[str]:
    return [r.strip() for r in refs.split(",") if r.strip()]


def is_yes(value: str | None) -> bool:
    return (value or "").strip().lower() in ("yes", "true", "1")


def read_csv(text: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))


def assembly_bom(stackup_bom: str) -> tuple[list[list[str]], set[str]]:
    """The assembly BOM rows (with header) from a `stackup bom` CSV, and the refs left out.

    Fails on an assembled line without an LCSC number: JLCPCB matches parts on it."""
    rows, left_out, missing = [ASSEMBLY_HEADER], set(), []
    for row in read_csv(stackup_bom):
        refs = split_refs(row["Refs"])
        if is_yes(row.get("Hand")) or is_yes(row.get("DNP")) or not row.get("MPN", "").strip():
            left_out.update(refs)
            continue
        if not row.get("LCSC", "").strip():
            missing.append(row["Refs"])
        rows.append([",".join(refs), row["Quantity"], row["Value"], row["Footprint"], row["MF"],
                     row["MPN"], row["LCSC"], row["Mouser"], row["DigiKey"]])
    if missing:
        raise ExportError(f"no LCSC number for assembled part(s): {'; '.join(missing)}")
    return rows, left_out


def bom_refs(text: str, column: str) -> list[str]:
    """Every designator in a BOM, one entry per part (so duplicates show)."""
    return [r for row in read_csv(text) for r in split_refs(row[column])]


def placement_refs(text: str, column: str) -> list[str]:
    return [row[column].strip() for row in read_csv(text)]


def jlcpcb_missing_lcsc(text: str) -> list[str]:
    return [row["Designator"] for row in read_csv(text) if not row.get("LCSC Part #", "").strip()]


def pcbway_missing_mpn(text: str) -> list[str]:
    return [row["Designator"] for row in read_csv(text) if not row.get("MPN", "").strip()]


def missing_layers(names: list[str], layers: str) -> list[str]:
    """Layers with no Gerber among a zip's file names. The fabs' tools and kicad-cli each spell the
    silkscreen and inner layers their own way, so either spelling counts."""
    aliases = {"F.SilkS": ("F_SilkS", "F_Silkscreen"), "B.SilkS": ("B_SilkS", "B_Silkscreen"),
               "In1.Cu": ("In1_Cu", "GND"), "In2.Cu": ("In2_Cu", "PWR")}
    stems = {n.rsplit(".", 1)[0].split("-", 1)[-1] for n in names if not n.endswith(".drl")}
    return [layer for layer in layers.split(",")
            if not stems & set(aliases.get(layer, (layer.replace(".", "_"),)))]


def drc_problems(report: str) -> list[str]:
    """Errors and unconnected pads from a `kicad-cli pcb drc --format report` file."""
    problems = []
    unconnected = re.search(r"Found (\d+) unconnected pads", report)
    if unconnected is None:
        problems.append("DRC report has no unconnected-pads count")
    elif int(unconnected.group(1)):
        problems.append(f"{unconnected.group(1)} unconnected pad(s)")
    if errors := len(re.findall(r";\s*error\b", report)):
        problems.append(f"{errors} DRC error(s)")
    return problems


def cross_check(files: dict[str, list[str]], left_out: set[str]) -> list[str]:
    """Problems that would make the assembly order wrong; empty when every file lists the same parts."""
    problems = []
    for name, refs in files.items():
        if dupes := sorted({r for r in refs if refs.count(r) > 1}):
            problems.append(f"{name} lists {', '.join(dupes)} more than once")
        if leaked := sorted(left_out & set(refs)):
            problems.append(f"{name} has hand-fitted or unbought parts: {', '.join(leaked)}")
    (first, ref_list), *rest = files.items()
    for name, refs in rest:
        if only := sorted(set(ref_list) - set(refs)):
            problems.append(f"in {first} but not {name}: {', '.join(only)}")
        if only := sorted(set(refs) - set(ref_list)):
            problems.append(f"in {name} but not {first}: {', '.join(only)}")
    return problems


# --- Thin wrappers around the tools ------------------------------------------------------------

def run(cmd: list, ok_codes=(0,)) -> subprocess.CompletedProcess:
    proc = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if proc.returncode not in ok_codes:
        raise ExportError(f"{' '.join(map(str, cmd))} exited {proc.returncode}:\n{proc.stderr or proc.stdout}")
    return proc


def stackup_cli() -> str:
    if found := shutil.which("stackup"):
        return found
    raise ExportError("no Stackup CLI: put stackup on PATH")


def plugin_dir(package: str, module: str, name: str) -> Path:
    for d in TOOLKIT_DIRS:
        if (d / package / module).is_file():
            return d
    raise ExportError(f"{name} plugin not found: install it from KiCad's Plugin and Content Manager")


# The plugin's own cli.py calls pcbnew.GetBoard(), which is None outside the editor; this hands it
# the board it loaded. Options come from the board's fabrication-toolkit-options.json, the file the plugin
# writes when run from KiCad.
TOOLKIT_RUNNER = r"""
import importlib, json, sys
import pcbnew
plugins, board_path, options_path = sys.argv[1:4]
sys.path.insert(0, plugins)
pkg = "com_github_bennymeg_JLC-Plugin-for-KiCad"
thread = importlib.import_module(pkg + ".thread")
O = importlib.import_module(pkg + ".options")
saved = json.load(open(options_path))
loaded = {}
_load = pcbnew.LoadBoard
def load(path):
    loaded["board"] = _load(path)
    return loaded["board"]
pcbnew.LoadBoard = load
pcbnew.GetBoard = lambda: loaded.get("board")
options = {
    O.ARCHIVE_NAME: saved["ARCHIVE_NAME"], O.EXTRA_LAYERS: saved["EXTRA_LAYERS"],
    O.ALL_ACTIVE_LAYERS_OPT: saved["ALL_ACTIVE_LAYERS"], O.EXTEND_EDGE_CUT_OPT: saved["EXTEND_EDGE_CUT"],
    O.ALTERNATIVE_EDGE_CUT_OPT: saved["ALTERNATIVE_EDGE_CUT"], O.AUTO_TRANSLATE_OPT: saved["AUTO TRANSLATE"],
    O.AUTO_FILL_OPT: saved["AUTO FILL"], O.EXCLUDE_DNP_OPT: saved["EXCLUDE DNP"],
    O.BACKUP_OPT: saved["BACKUP_OPT"],
}
thread.ProcessThread(wx=None, cli=board_path, options=options, openBrowser=False, nonInteractive=True).join()
"""


# PCBWay's plugin packages the board, then uploads it. This loads only its packaging module
# (process.py), under a stand-in package so the plugin's __init__ and upload thread never run.
PCBWAY_RUNNER = r"""
import importlib, os, sys, types
import pcbnew
package_dir, board_path, dest = sys.argv[1:4]
board = pcbnew.LoadBoard(board_path)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.GetBoard = lambda: board
package = types.ModuleType("pcbway")
package.__path__ = [package_dir]
sys.modules["pcbway"] = package
process = importlib.import_module("pcbway.process").PCBWayProcess()
process.get_gerber_file(dest)
process.get_netlist_file(dest)
process.get_components_file(dest)
"""


def scratch_copy(board: Path, tmp: Path) -> None:
    for suffix in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
        src = board.with_suffix(suffix)
        if src.is_file():
            shutil.copy2(src, tmp / src.name)


def run_pcbway(board: Path, dest: Path) -> tuple[str, str]:
    """Write PCBWay's package to dest and return its BOM and positions."""
    package = plugin_dir(PCBWAY_PKG, "process.py", "PCBWay") / PCBWAY_PKG
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        scratch_copy(board, tmp)
        runner, made = tmp / "run_pcbway.py", tmp / "made"
        runner.write_text(PCBWAY_RUNNER)
        made.mkdir()
        run([KICAD_PYTHON, runner, package, tmp / board.name, made])
        bom, positions = made / "PCBWay_bom.csv", made / "PCBWay_positions.csv"
        for f in (bom, positions, made / "PCBWay_netlist.ipc"):
            if not f.is_file():
                raise ExportError(f"PCBWay's plugin didn't write {f.name}")
        write_zip(dest, sorted(made.iterdir()))
        return bom.read_text(), positions.read_text()


def write_zip(dest: Path, files: list[Path]) -> None:
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, p.name)


def run_toolkit(board: Path, options: Path, dest: Path) -> str:
    """Run the Fabrication Toolkit on a scratch copy of the board, move its files to dest, and return
    the archive name they start with."""
    archive = json.loads(options.read_text())["ARCHIVE_NAME"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        scratch_copy(board, tmp)
        runner = tmp / "run_toolkit.py"
        runner.write_text(TOOLKIT_RUNNER)
        run([KICAD_PYTHON, runner, plugin_dir(TOOLKIT_PKG, "thread.py", "Fabrication Toolkit"),
             tmp / board.name, options])
        made = tmp / "production"
        expected = [f"{archive}.zip", f"{archive}_bom.csv", f"{archive}_positions.csv",
                    f"{archive}_designators.csv", "netlist.ipc"]
        if missing := [f for f in expected if not (made / f).is_file()]:
            raise ExportError(f"Fabrication Toolkit didn't write {', '.join(missing)}")
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        for f in expected:
            shutil.copy2(made / f, dest / f)
    return archive


def export(name: str, kicad_cli: Path) -> None:
    home = ROOT / "PCB" / name
    board, out = home / f"{name}.kicad_pcb", home / "production"
    dirs = {d: out / d for d in ("bom", "gerbers", "placement", "misc")}
    for d in ("gerbers", "placement"):
        if dirs[d].exists():
            shutil.rmtree(dirs[d])
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    drc = dirs["misc"] / f"{name}-drc.rpt"
    run([kicad_cli, "pcb", "drc", "--refill-zones", "--severity-all", "--format", "report", "-o", drc, board],
        ok_codes=(0, 5))
    if problems := drc_problems(drc.read_text()):
        raise ExportError(f"DRC ({drc.relative_to(ROOT)}): " + "; ".join(problems))

    g = f"{dirs['gerbers']}/"
    run([kicad_cli, "pcb", "export", "gerbers", "-l", LAYERS, "--subtract-soldermask", "--check-zones", "-o", g, board])
    run([kicad_cli, "pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm",
         "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", "-o", g, board])
    pos = dirs["placement"] / f"{name}-pos.csv"
    run([kicad_cli, "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
         "--exclude-dnp", "-o", pos, board])
    run([kicad_cli, "pcb", "export", "ipcd356", "-o", dirs["gerbers"] / f"{name}.d356", board])
    # Exits 2 when a part has no STEP model, but still writes the file.
    step = dirs["misc"] / f"{name}.step"
    step.unlink(missing_ok=True)
    run([kicad_cli, "pcb", "export", "step", "--force", "-o", step, board], ok_codes=(0, 2))
    if not step.is_file():
        raise ExportError("kicad-cli didn't write the STEP model")

    # `stackup bom` exits 1 when a line has no MPN but still writes the BOM.
    purchasing = run([stackup_cli(), "bom", home / "stackup" / "board.kdl", "--locked"], ok_codes=(0, 1)).stdout
    (dirs["bom"] / f"{name}-bom.csv").write_text(purchasing)
    assembly, left_out = assembly_bom(purchasing)
    assembly_path = dirs["bom"] / f"{name}-bom-assembly.csv"
    with assembly_path.open("w", newline="") as f:
        csv.writer(f, quoting=csv.QUOTE_ALL).writerows(assembly)

    jlc = out / "jlcpcb"
    archive = run_toolkit(board, home / "fabrication-toolkit-options.json", jlc)
    jlc_bom = (jlc / f"{archive}_bom.csv").read_text()
    if missing := jlcpcb_missing_lcsc(jlc_bom):
        raise ExportError(f"JLCPCB BOM has no LCSC number for {', '.join(missing)}: sync the PCB from Stackup")

    positions = jlc / f"{archive}_positions.csv"

    pcbway_zip = home / f"{name}.kicad_pcb.zip"
    pcbway_bom, pcbway_positions = run_pcbway(board, pcbway_zip)
    if missing := pcbway_missing_mpn(pcbway_bom):
        raise ExportError(f"PCBWay BOM has no MPN for {', '.join(missing)}: sync the PCB from Stackup")

    problems = cross_check({
        "the assembly BOM": bom_refs(assembly_path.read_text(), "Designator"),
        "the placement file": placement_refs(pos.read_text(), "Ref"),
        "the JLCPCB BOM": bom_refs(jlc_bom, "Designator"),
        "the JLCPCB positions": placement_refs(positions.read_text(), "Designator"),
        "the PCBWay BOM": bom_refs(pcbway_bom, "Designator"),
        "the PCBWay positions": placement_refs(pcbway_positions, "designator"),
    }, left_out)
    if problems:
        raise ExportError("assembly files disagree:\n  " + "\n  ".join(problems))

    files = sorted(p for p in dirs["gerbers"].iterdir()
                   if p.suffix in (".drl", ".gbrjob", ".d356") or (p.suffix.startswith(".g") and "drl_map" not in p.name))
    gerbers_zip = dirs["gerbers"] / f"{name}-gerbers.zip"
    write_zip(gerbers_zip, files)
    for path in (gerbers_zip, jlc / f"{archive}.zip", pcbway_zip):
        with zipfile.ZipFile(path) as z:
            if missing := missing_layers(z.namelist(), LAYERS):
                raise ExportError(f"{path.name} has no Gerber for {', '.join(missing)}")
            if sum(n.endswith(".drl") for n in z.namelist()) != 2:
                raise ExportError(f"{path.name} doesn't have one PTH and one NPTH drill file")

    print(f"assembled: {len(assembly) - 1} BOM lines, {len(placement_refs(pos.read_text(), 'Ref'))} placements; "
          f"assembly BOM, placement file, JLCPCB and PCBWay files agree")
    print(f"left out (hand-fitted or not bought): {', '.join(sorted(left_out))}")
    print(f"{name}-gerbers.zip: {', '.join(p.name for p in files)}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("board", choices=BOARDS)
    ap.add_argument("--kicad-cli", type=Path, default=KICAD_CLI)
    args = ap.parse_args()
    try:
        export(args.board, args.kicad_cli)
    except ExportError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

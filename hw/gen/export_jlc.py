"""Exports JLCPCB fabrication + assembly files for hw/panel/panel.kicad_pcb into hw/fab/out/.

    gerbers.zip      Gerbers + Excellon drill (upload to JLCPCB)
    bom.csv          Comment, Designator, Footprint, LCSC Part #, MPN  (JLCPCB BOM format)
    cpl.csv          Designator, Mid X, Mid Y, Layer, Rotation          (JLCPCB CPL format)

Parts marked DNP, excluded from BOM/position files, or without a real MPN (test pads, the PCB
antenna, the Tag-Connect footprint, fiducials, tooling holes) are left out.
Rotations are KiCad's: check every part in JLCPCB's placement preview before paying.
"""
import csv
import os
import shutil
import subprocess
import sys
import zipfile

import pcbnew

KCLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
HW = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PCB = os.path.join(HW, "panel", "panel.kicad_pcb")
OUT = os.path.join(HW, "fab", "out")
SKIP_MPN = ("", "TESTPAD", "N.C.")


def run(*args):
    r = subprocess.run([KCLI, *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)


def gerbers():
    g = os.path.join(OUT, "gerbers")
    shutil.rmtree(g, ignore_errors=True)
    os.makedirs(g)
    run("pcb", "export", "gerbers", "--layers",
        "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask", "-o", g + os.sep, PCB)
    run("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--excellon-units", "mm",
        "-o", g + os.sep, PCB)
    with zipfile.ZipFile(os.path.join(OUT, "gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(g)):
            z.write(os.path.join(g, f), f)
    return len(os.listdir(g))


def assembly():
    board = pcbnew.LoadBoard(PCB)
    groups, cpl, skipped = {}, [], []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        fields = {f.GetName(): f.GetText() for f in fp.GetFields()}
        mpn, lcsc = fields.get("MPN", ""), fields.get("LCSC", "")
        if (fp.IsDNP() or fp.IsExcludedFromBOM() or fp.IsExcludedFromPosFiles() or mpn in SKIP_MPN
                or mpn.startswith(("PCB trace", "TC2030", "TBD")) or ref.startswith("KiKit")):
            skipped.append(ref)
            continue
        fpname = fp.GetFPID().GetLibItemName().wx_str()
        key = (fp.GetValue(), fpname, lcsc, mpn)
        groups.setdefault(key, []).append(ref)
        pos = fp.GetPosition()
        cpl.append([ref, f"{pcbnew.ToMM(pos.x):.3f}mm", f"{-pcbnew.ToMM(pos.y):.3f}mm",
                    "Bottom" if fp.IsFlipped() else "Top", f"{fp.GetOrientationDegrees() % 360:.1f}"])
    with open(os.path.join(OUT, "bom.csv"), "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Qty"])
        for (val, fpn, lcsc, mpn), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(sorted(refs)), fpn, lcsc, mpn, len(refs)])
    with open(os.path.join(OUT, "cpl.csv"), "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(sorted(cpl))
    return groups, len(cpl), skipped


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    n = gerbers()
    groups, placed, skipped = assembly()
    no_lcsc = sorted({k[3] for k in groups if not k[2]})
    print(f"gerbers+drill files: {n}; BOM lines: {len(groups)}; placements: {placed}; skipped: {len(skipped)}")
    print("BOM lines without an LCSC number (fill in, or order via global sourcing):")
    for m in no_lcsc:
        print("  ", m)

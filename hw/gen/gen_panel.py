"""Builds hw/panel/panel.kicad_pcb: one base + 10 tags, snap-off mouse bites, JLCPCB rails.

Layout (top view, 72 x 88 mm):
    +--------------- 5 mm rail, 2 fiducials, 2 tooling holes ---------------+
    |                     base 62 x 26 (antenna at right end)               |
    |  tag  tag  tag  tag      <- tags rotated 90 deg: 14 x 24, antenna up  |
    |  tag  tag  tag  tag      <- second row, antenna down                  |
    +---------------------------- 5 mm rail ------------------------------- +

Tabs (5 mm, JLCPCB minimum with mouse bites) only on the long sides of each tag, and on the
top/bottom edges of the base, so no tab touches an antenna end.
Mouse bites: 0.5 mm holes, 0.75 mm pitch (JLCPCB: 0.5-0.8 mm holes, 0.2-0.3 mm between holes).
"""
import os

from kikit import panelize
from kikit.units import mm, deg
from kikit.panelize import Origin
from pcbnew import VECTOR2I

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAG = os.path.join(HW, "tag", "tag.kicad_pcb")
BASE = os.path.join(HW, "base", "base.kicad_pcb")
OUT = os.path.join(HW, "panel", "panel.kicad_pcb")

GAP = 2 * mm          # board-to-board spacing (JLCPCB: 1.6 or 2 mm)
RAIL = 5 * mm         # JLCPCB SMT tooling edge
TAG_W, TAG_H = 11 * mm, 26 * mm   # after 90 deg rotation
BASE_W, BASE_H = 62 * mm, 26 * mm
TAGS_PER_ROW = 5     # 5 x 11 mm + 4 x 2 mm gaps = 63 mm, about the base width


def dedupe_mouse_bites(path, min_gap=0.7):
    """Where two tab cuts meet, KiKit drills overlapping mouse-bite holes; keep only one of each cluster."""
    import pcbnew
    board = pcbnew.LoadBoard(path)
    kept, removed = [], 0
    for fp in list(board.GetFootprints()):
        if not fp.GetReference().startswith("KiKit_MB"):
            continue
        x, y = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
        if any((x - kx) ** 2 + (y - ky) ** 2 < min_gap ** 2 for kx, ky in kept):
            board.Remove(fp)
            removed += 1
        else:
            kept.append((x, y))
    board.Save(path)
    print(f"mouse bites: {len(kept)} kept, {removed} overlapping removed")


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    panel = panelize.Panel(OUT)
    panel.inheritDesignSettings(BASE)
    panel.inheritProperties(BASE)

    def ren(prefix):
        return lambda n, ref: f"{prefix}{ref}"

    # Base on top
    panel.appendBoard(BASE, VECTOR2I(0, 0), origin=Origin.Center, tolerance=1 * mm, inheritDrc=False,
                      refRenamer=ren("B_"), netRenamer=lambda n, name: f"B-{name}")
    # Two rows of four tags
    y1 = BASE_H / 2 + GAP + TAG_H / 2
    y2 = y1 + TAG_H + GAP
    x0 = -(TAGS_PER_ROW * TAG_W + (TAGS_PER_ROW - 1) * GAP) / 2 + TAG_W / 2
    n = 0
    for row, (y, rot) in enumerate(((y1, 90), (y2, -90))):
        for i in range(TAGS_PER_ROW):
            n += 1
            x = x0 + i * (TAG_W + GAP)
            panel.appendBoard(TAG, VECTOR2I(int(x), int(y)), origin=Origin.Center, rotationAngle=rot * deg,
                              tolerance=1 * mm, inheritDrc=False, refRenamer=ren(f"T{n}_"),
                              netRenamer=lambda k, name, n=n: f"T{n}-{name}")

    # Tabs are computed against "ghost" frame substrates, then the real frame is added (as KiKit's CLI does)
    from kikit.panelize_ui_impl import dummyFramingSubstrate
    ghosts = dummyFramingSubstrate(panel.substrates, {"framing": {"type": "frame", "hspace": GAP, "vspace": GAP}})
    panel.buildPartitionLineFromBB(ghosts)
    panel.buildTabAnnotationsFixed(hcount=3, vcount=2, hwidth=5 * mm, vwidth=5 * mm,
                                   minDistance=8 * mm, ghostSubstrates=ghosts)
    # Keep only tabs that point away from long sides: tags (rotated) -> tabs pointing +-x,
    # base -> tabs pointing +-y. That keeps every antenna end free of tabs.
    # Base (index 0): only its top edge (-y) and its left, non-antenna end (-x); its bottom edge
    # faces the tags' antenna ends.
    for idx, s in enumerate(panel.substrates):
        if idx == 0:
            s.annotations = [a for a in s.annotations if a.direction[1] > 0.5 or a.direction[0] > 0.5]  # KiKit tab direction points into the gap from the far side
        else:
            s.annotations = [a for a in s.annotations if abs(a.direction[0]) > 0.5]
    cuts = panel.buildTabsFromAnnotations(fillet=1 * mm)
    panel.makeFrame(RAIL, RAIL, GAP, GAP)
    panel.makeMouseBites(cuts, diameter=0.5 * mm, spacing=0.75 * mm, offset=0 * mm, prolongation=0.5 * mm)  # holes centred on the edge
    panel.addMillFillets(1 * mm)
    # JLCPCB SMT: 1 mm fiducials ~3.85 mm from the edges, 2 mm tooling holes in the rails
    panel.addCornerFiducials(4, horizontalOffset=12 * mm, verticalOffset=3.85 * mm,
                             copperDiameter=1 * mm, openingDiameter=2 * mm)
    panel.addCornerTooling(4, horizontalOffset=3.5 * mm, verticalOffset=2.5 * mm, diameter=2 * mm)
    panel.addText("tracker tag+base panel - JLCJLCJLCJLC", VECTOR2I(0, int(-BASE_H / 2 - GAP - RAIL / 2)),
                  width=int(1 * mm), height=int(1 * mm), thickness=int(0.15 * mm))
    panel.save(reconstructArcs=True, refillAllZones=True)
    dedupe_mouse_bites(OUT)
    # Same rules and library tables as the boards, so DRC and the footprint links resolve
    import shutil
    for f in ("fp-lib-table", "sym-lib-table"):
        shutil.copy(os.path.join(HW, "base", f), os.path.join(HW, "panel", f))
    with open(os.path.join(HW, "base", "base.kicad_pro")) as fh:
        pro = fh.read().replace("base.kicad_pro", "panel.kicad_pro")
    with open(os.path.join(HW, "panel", "panel.kicad_pro"), "w") as fh:
        fh.write(pro)
    print("panel written:", OUT)


if __name__ == "__main__":
    main()

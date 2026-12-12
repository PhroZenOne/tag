"""Generates hw/<board>/<board>.kicad_pcb from design.py: outline, placed footprints with nets,
GND pours on both layers, antenna keep-outs and JLCPCB-oriented design rules.

Placement is a starting point. Tracks are NOT generated: route by hand in KiCad, copying the
Nordic reference layout for the RF and decoupling area.
"""
import math
import os
import sys

import pcbnew

import design
from gen_sch import uid

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MM = pcbnew.FromMM


def load_fp(fpid):
    lib, name = fpid.split(":")
    path = os.path.join(HW, "lib", "tracker.pretty") if lib == "tracker" else f"{design.KI}/{lib}.pretty"
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        sys.exit(f"footprint not found: {fpid}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def outline(board, w, h, r):
    """Rounded rectangle centred on (0, 0) on Edge.Cuts."""
    x1, y1, x2, y2 = -w / 2, -h / 2, w / 2, h / 2

    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1]))); s.SetEnd(pcbnew.VECTOR2I(MM(b[0]), MM(b[1])))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)

    def arc(c, start_deg):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        s.SetCenter(pcbnew.VECTOR2I(MM(c[0]), MM(c[1])))
        a = math.radians(start_deg)
        s.SetStart(pcbnew.VECTOR2I(MM(c[0] + r * math.cos(a)), MM(c[1] + r * math.sin(a))))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)

    seg((x1 + r, y1), (x2 - r, y1)); seg((x2, y1 + r), (x2, y2 - r))
    seg((x2 - r, y2), (x1 + r, y2)); seg((x1, y2 - r), (x1, y1 + r))
    arc((x2 - r, y1 + r), 270); arc((x2 - r, y2 - r), 0); arc((x1 + r, y2 - r), 90); arc((x1 + r, y1 + r), 180)


def poly(pts):
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts:
        ch.Append(MM(x), MM(y))
    ch.SetClosed(True)
    return ch


def zone(board, net, layer, pts, name=""):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.Outline().AddOutline(poly(pts))
    z.SetLocalClearance(MM(0.12))
    z.SetMinThickness(MM(0.12))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(MM(0.2)); z.SetThermalReliefSpokeWidth(MM(0.2))
    z.SetZoneName(name)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)


def keepout(board, pts, name, tracks_ok=True):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowTracks(not tracks_ok)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    z.Outline().AddOutline(poly(pts))
    z.SetZoneName(name)
    board.Add(z)


def rules(board):
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(MM(0.8))
    ds.m_TrackMinWidth = MM(0.1)          # JLCPCB 2-layer 1 oz: 0.10/0.10 mm
    ds.m_MinClearance = MM(0.1)
    ds.m_ViasMinSize = MM(0.25)           # JLCPCB: 0.15 hole / 0.25 via only on <=1 mm boards, ENIG
    ds.m_MinThroughDrill = MM(0.15)
    ds.m_ViasMinAnnularWidth = MM(0.05)
    ds.m_CopperEdgeClearance = MM(0.3)
    ds.m_SilkClearance = MM(0.1)
    ds.m_HoleToHoleMin = MM(0.2)
    ds.m_HoleClearance = MM(0.2)        # JLCPCB: via hole to track 0.2 mm
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(MM(0.15)); nc.SetClearance(MM(0.1)); nc.SetViaDiameter(MM(0.45)); nc.SetViaDrill(MM(0.2))


ANCHORS = {"U1", "BT1", "AE1", "J1"}  # J1: TC2030 hole positions are chosen in design.py


def relax(board, w, h, keepouts, margin=0.15, iters=400, extra_fixed=()):
    """Pushes overlapping courtyards apart (top side only), keeping ANCHORS fixed.

    A crude starting placement for hand routing: parts stay near where design.py put them.
    """
    fps = [f for f in board.GetFootprints() if not f.IsFlipped()]
    kx = min((min(x for x, _ in pts) for _, pts in keepouts), default=w / 2)

    def bb(f):
        f.BuildCourtyardCaches()
        b = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
        return [pcbnew.ToMM(v) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())]

    # Through-hole pads of bottom-side parts (battery holder) also block the top side
    obst = {}
    for f in board.GetFootprints():
        if f.IsFlipped():
            for pad in f.Pads():
                if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    b = pad.GetBoundingBox()
                    obst[f"{f.GetReference()}.{pad.GetNumber()}"] = [pcbnew.ToMM(b.GetLeft()) - 0.4, pcbnew.ToMM(b.GetTop()) - 0.4,
                                                                      pcbnew.ToMM(b.GetRight()) + 0.4, pcbnew.ToMM(b.GetBottom()) + 0.4]
    fixed = ANCHORS | set(obst) | set(extra_fixed)

    class Obst:
        def __init__(self, r): self.r = r
        def GetReference(self): return self.r

    for _ in range(iters):
        moved = False
        boxes = {f.GetReference(): bb(f) for f in fps}
        boxes.update(obst)
        allf = fps + [Obst(r) for r in obst]
        for i, a in enumerate(allf):
            for b in allf[i + 1:]:
                A, B = boxes[a.GetReference()], boxes[b.GetReference()]
                ox = min(A[2], B[2]) - max(A[0], B[0])
                oy = min(A[3], B[3]) - max(A[1], B[1])
                if ox <= 0 or oy <= 0:
                    continue
                mover, other = (b, A) if a.GetReference() in fixed or (b.GetReference() not in fixed and
                                 (B[2] - B[0]) * (B[3] - B[1]) <= (A[2] - A[0]) * (A[3] - A[1])) else (a, B)
                if mover.GetReference() in fixed:
                    continue
                M = boxes[mover.GetReference()]
                cands = [(other[2] - M[0] + margin, 0), (other[0] - M[2] - margin, 0),
                         (0, other[3] - M[1] + margin), (0, other[1] - M[3] - margin)]
                best = None
                for dx, dy in sorted(cands, key=lambda c: abs(c[0]) + abs(c[1])):
                    nb = [M[0] + dx, M[1] + dy, M[2] + dx, M[3] + dy]
                    if nb[0] < -w / 2 + 0.3 or nb[2] > w / 2 - 0.3 or nb[1] < -h / 2 + 0.3 or nb[3] > h / 2 - 0.3:
                        continue
                    if nb[2] > kx and mover.GetReference() not in ("C20", "C21", "R20"):
                        continue
                    if any(min(nb[2], boxes[r][2]) > max(nb[0], boxes[r][0]) and
                           min(nb[3], boxes[r][3]) > max(nb[1], boxes[r][1]) for r in fixed & boxes.keys()
                           if r != mover.GetReference()):
                        continue
                    best = (dx, dy)
                    break
                if best is None:
                    continue
                pos = mover.GetPosition()
                mover.SetPosition(pcbnew.VECTOR2I(pos.x + MM(best[0]), pos.y + MM(best[1])))
                boxes[mover.GetReference()] = bb(mover)
                moved = True
        if not moved:
            return
    print("relax: overlaps remain after", iters, "iterations")


NETCLASSES = {
    # name: (track, clearance, via_diameter, via_drill, nets)
    # Tag: 0.1 mm default so tracks can leave the nRF52805's 0.4 mm-pitch balls (JLCPCB minimum).
    "tag": {"Default": (0.1, 0.1, 0.45, 0.2, []),
            "Power": (0.15, 0.1, 0.45, 0.2, ["VBAT", "DCC", "DCC_L", "DEC4", "DEC1"]),
            "RF": (0.3, 0.15, 0.45, 0.2, ["ANT", "RF_MID", "RF", "ANT_FEED"])},
    # Base: QFN48 pins are 0.4 mm pitch, so power stays 0.2 mm at the chip; RF short and 0.3 mm.
    "base": {"Default": (0.15, 0.1, 0.45, 0.2, []),
             "Power": (0.2, 0.1, 0.45, 0.2, ["VBAT", "VDD", "SW", "DCC", "DCC_L", "DEC4", "BUZ_N", "MOT_N", "GND"]),
             "RF": (0.3, 0.15, 0.45, 0.2, ["ANT", "RF", "ANT_FEED"])},
}


def write_project(board_name):
    """Rules live in the .kicad_pro, so kicad-cli DRC uses them. JLCPCB 2-layer, 0.8 mm, ENIG."""
    import json
    classes, patterns = [], []
    for i, (name, (tw, cl, vd, vdr, nets)) in enumerate(NETCLASSES[board_name].items()):
        classes.append({
            "name": name, "clearance": cl, "track_width": tw, "via_diameter": vd, "via_drill": vdr,
            "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2, "diff_pair_gap": 0.25,
            "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12, "line_style": 0,
            "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
            "priority": 2147483647 if name == "Default" else i})
        patterns += [{"netclass": name, "pattern": "/" + n} for n in nets]
    pro = {
        "meta": {"filename": board_name + ".kicad_pro", "version": 3},
        "board": {"design_settings": {"rules": {
            "min_clearance": 0.1, "min_track_width": 0.1, "min_via_diameter": 0.25,
            "min_through_hole_diameter": 0.15, "min_via_annular_width": 0.05,
            "min_copper_edge_clearance": 0.5,  # with edge-centred mouse bites (0.25 mm into the board) this leaves 0.25 mm "min_hole_to_hole": 0.2, "min_hole_clearance": 0.2,
            "min_silk_clearance": 0.0, "min_text_height": 0.6, "solder_mask_to_copper_clearance": 0.0}}},
        "net_settings": {"meta": {"version": 4}, "classes": classes, "netclass_patterns": patterns},
    }
    with open(os.path.join(HW, board_name, board_name + ".kicad_pro"), "w") as fh:
        json.dump(pro, fh, indent=2)


def build(board_name, parts, w, h, r, keepouts):
    out = os.path.join(HW, board_name, board_name + ".kicad_pcb")
    forced = "--force" in sys.argv or f"--force={board_name}" in sys.argv
    if os.path.exists(out) and not forced:
        old = pcbnew.LoadBoard(out)
        if len(old.GetTracks()) > 0:
            print(f"{board_name}: has tracks, not regenerated (use --force or --force=NAME to discard the routing)")
            return out
    write_project(board_name)
    board = pcbnew.BOARD()
    rules(board)
    nets = {}
    for p in parts:
        for _, _, n in p["pins"]:
            if n and n not in nets:
                ni = pcbnew.NETINFO_ITEM(board, "/" + n)
                board.Add(ni)
                nets[n] = ni
    for p in parts:
        fp = load_fp(p["fp"])
        fp.SetReference(p["ref"])
        fp.SetValue(p["value"])
        for k in ("MPN", "LCSC"):
            fp.SetField(k, p[k.lower()])
        fp.SetField("Description", p["desc"])
        for k in ("MPN", "LCSC", "Description"):
            fld = next(f for f in fp.GetFields() if f.GetName() == k)
            fld.SetVisible(False)
            fld.SetLayer(pcbnew.F_Fab)
        fp.Reference().SetVisible(False)  # boards are too dense for silkscreen refs; see F.Fab
        fp.SetPath(pcbnew.KIID_PATH("/" + uid(board_name, "sym", p["ref"])))
        board.Add(fp)
        fp.SetPosition(pcbnew.VECTOR2I(MM(p["x"]), MM(p["y"])))
        fp.SetOrientationDegrees(p["rot"])
        if p["side"] == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        if p["dnp"]:
            fp.SetDNP(True); fp.SetExcludedFromBOM(True); fp.SetExcludedFromPosFiles(True)
        pinnet = {n: net for n, _, net in p["pins"]}
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num == "":
                continue  # paste-only apertures
            net = pinnet.get(num)
            if num not in pinnet:
                # exposed pads that share a number with a pin are handled by the lookup above
                net = None
            if net:
                pad.SetNet(nets[net])
            elif num in pinnet:
                # Match the name eeschema gives a no-connect pin, so the parity check passes
                name = next(nm for n, nm, _ in p["pins"] if n == num).replace("/", "{slash}")
                nc = pcbnew.NETINFO_ITEM(board, f"unconnected-({p['ref']}-{name}-Pad{num})")
                board.Add(nc)
                pad.SetNet(nc)
    relax(board, w, h, keepouts, extra_fixed=design.FIXED.get(board_name, ()))
    outline(board, w, h, r)
    full = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone(board, nets["GND"], layer, full, "GND")
    for name, pts in keepouts:
        keepout(board, pts, name)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    out = os.path.join(HW, board_name, board_name + ".kicad_pcb")
    board.Save(out)
    return out


if __name__ == "__main__":
    k = design.TAG_ANT_KEEPOUT_X
    tw, th = design.TAG_W, design.TAG_H
    print(build("tag", design.TAG, tw, th, 1.5,
                [("ANT_KEEPOUT", [(k, -th / 2), (tw / 2, -th / 2), (tw / 2, th / 2), (k, th / 2)])]))
    bw, bh = design.BASE_W, design.BASE_H
    # TI SWRA117D IFA sits at the +x end; keep ground out of the area around the radiating arms
    print(build("base", design.BASE, bw, bh, 2.0,
                [("ANT_KEEPOUT", [(design.BASE_ANT_KEEPOUT_X, -bh / 2), (bw / 2, -bh / 2), (bw / 2, bh / 2),
                                  (design.BASE_ANT_KEEPOUT_X, bh / 2)])]))

"""Autoroutes hw/<board>/<board>.kicad_pcb with Freerouting (CLI build, bundled runtime).

    python route.py tag base        # route these boards (default: both)

Steps: export Specctra DSN -> freerouting-cli -> import SES -> refill zones -> save.
Existing tracks are kept and passed to Freerouting as pre-routed. Review the RF area by hand afterwards.
"""
import os
import subprocess
import sys

import pcbnew

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FR = os.path.expanduser(r"~\tools\freerouting\cli\freerouting-cli.exe")
PASSES = 40


VD, DRILL, CLR = 0.45, 0.2, 0.2


def obstacles(board, skip_gnd=False):
    """Returns (obst, far): copper to keep a new GND via away from, and a test for a via position."""
    import math
    MM = pcbnew.ToMM
    vd, clr = VD, CLR
    obst = []  # (kind, geometry, keep-away radius)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if skip_gnd and p.GetNetname() == "/GND":
                continue
            b = p.GetBoundingBox()
            obst.append(("box", (MM(b.GetLeft()), MM(b.GetTop()), MM(b.GetRight()), MM(b.GetBottom())), vd / 2 + clr))
        c = fp.GetCourtyard(pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu) if False else None
    for t in board.GetTracks():
        if skip_gnd and t.GetNetname() == "/GND" and t.GetClass() != "PCB_VIA":
            continue  # GND vias still count: drilled holes need 0.2 mm between them
        if t.GetClass() == "PCB_VIA":
            obst.append(("pt", (MM(t.GetPosition().x), MM(t.GetPosition().y)), vd + 0.2))
        else:
            obst.append(("seg", (MM(t.GetStart().x), MM(t.GetStart().y), MM(t.GetEnd().x), MM(t.GetEnd().y)),
                         MM(t.GetWidth()) / 2 + vd / 2 + clr))

    def far(x, y):
        for kind, g, r in obst:
            if kind == "box":
                dx = max(g[0] - x, 0, x - g[2]); dy = max(g[1] - y, 0, y - g[3])
                if math.hypot(dx, dy) < r: return False
            elif kind == "pt":
                if math.hypot(g[0] - x, g[1] - y) < r: return False
            else:
                ax, ay, bx, by = g; vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy
                u = 0 if L2 == 0 else max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / L2))
                if math.hypot(ax + u * vx - x, ay + u * vy - y) < r: return False
        return True

    return obst, far


def add_via(board, x, y):
    F = pcbnew.FromMM
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(F(x), F(y))); v.SetWidth(F(VD)); v.SetDrill(F(DRILL))
    v.SetNet(board.FindNet("/GND")); board.Add(v)


def stitch(board, pitch=1.6, edge=1.5, keepout_x=None):
    """Adds GND vias on a grid wherever both layers are free, tying the two GND pours together."""
    MM = pcbnew.ToMM
    obst, far = obstacles(board)
    bb = board.GetBoardEdgesBoundingBox()
    x0, y0, x1, y1 = MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())
    n = 0
    y = y0 + edge
    while y <= y1 - edge:
        x = x0 + edge
        while x <= x1 - edge:
            if (keepout_x is None or x < keepout_x - 1.0) and far(x, y):
                add_via(board, x, y)
                obst.append(("pt", (x, y), VD + 0.2)); n += 1
            x += pitch
        y += pitch
    return n


def fix_islands(board):
    """After a fill: puts a GND via inside every GND pour fragment that is not the largest on its layer."""
    MM, F = pcbnew.ToMM, pcbnew.FromMM
    added = 0
    ebb = board.GetBoardEdgesBoundingBox()
    ex0, ey0, ex1, ey1 = MM(ebb.GetLeft()) + 1.1, MM(ebb.GetTop()) + 1.1, MM(ebb.GetRight()) - 1.1, MM(ebb.GetBottom()) - 1.1
    for z in board.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != "/GND":
            continue
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            if not z.IsOnLayer(layer):
                continue
            polys = z.GetFilledPolysList(layer)
            areas = [polys.Outline(i).Area() for i in range(polys.OutlineCount())]
            if len(areas) < 2:
                continue
            main = areas.index(max(areas))
            _, far = obstacles(board, skip_gnd=True)
            for i in range(polys.OutlineCount()):
                if i == main:
                    continue
                ol = polys.Outline(i)
                bb = ol.BBox()
                found = False
                y = MM(bb.GetTop())
                while y <= MM(bb.GetBottom()) and not found:
                    x = MM(bb.GetLeft())
                    while x <= MM(bb.GetRight()) and not found:
                        # the whole via pad must sit inside the fragment
                        inside = polys.Contains(pcbnew.VECTOR2I(F(x), F(y)), i)  # respects holes
                        if inside and ex0 <= x <= ex1 and ey0 <= y <= ey1 and far(x, y):
                            add_via(board, x, y); added += 1; found = True
                        x += 0.1
                    y += 0.1
    return added


KEEPOUT_X = {"tag": 8.5, "base": 25.6}  # antenna zones (design.py): no stitching vias there


def route(name):
    pcb = os.path.join(HW, name, name + ".kicad_pcb")
    work = os.path.join(HW, name, "route")
    os.makedirs(work, exist_ok=True)
    dsn, ses = os.path.join(work, name + ".dsn"), os.path.join(work, name + ".ses")
    board = pcbnew.LoadBoard(pcb)
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        sys.exit(f"{name}: DSN export failed")
    r = subprocess.run([FR, "-de", dsn, "-do", ses, "-mp", str(PASSES)], capture_output=True, text=True)
    log = os.path.join(work, "freerouting.log")
    with open(log, "w", encoding="utf8") as fh:
        fh.write(r.stdout + r.stderr)
    if r.returncode or not os.path.exists(ses):
        sys.exit(f"{name}: Freerouting failed, see {log}")
    board = pcbnew.LoadBoard(pcb)
    if not pcbnew.ImportSpecctraSES(board, ses):
        sys.exit(f"{name}: SES import failed")
    # Saving rewrites the project's rules from the board, so restate JLCPCB's hole limits here
    ds = board.GetDesignSettings()
    ds.m_HoleClearance = pcbnew.FromMM(0.2)
    ds.m_HoleToHoleMin = pcbnew.FromMM(0.2)
    n = stitch(board, keepout_x=KEEPOUT_X.get(name))
    for z in board.Zones():
        if not z.GetIsRuleArea():
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)  # drop unconnected pour fragments
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    k = fix_islands(board)
    if k:
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(pcb)
    print(f"{name}: {len(board.GetTracks())} tracks/vias, {n} GND stitching vias, {k} island vias")


if __name__ == "__main__":
    for b in sys.argv[1:] or ["tag", "base"]:
        route(b)

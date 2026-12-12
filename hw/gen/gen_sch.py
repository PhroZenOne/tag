"""Generates hw/lib/tracker.kicad_sym and one schematic per board from design.py.

Every symbol pin gets a net label at its end, so connectivity is exactly the netlist in design.py.
Unconnected pins get a no-connect flag. All pins are 'passive' so ERC only checks connectivity.
"""
import json
import os
import re
import uuid

import design

HW = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NS = uuid.UUID("6f1b6a1e-3c51-4d3b-9a43-6a9a3f1e0b11")
G = 2.54


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def symbol_key(p):
    names = tuple((n, nm) for n, nm, _ in p["pins"])
    pre = re.match(r"[A-Z]+", p["ref"]).group(0)
    if len(names) <= 2 and all(n == nm for n, nm in names):
        return {"C": "C", "R": "R", "L": "L", "TP": "TestPoint", "D": "D"}.get(pre, pre + "_2pin") if len(names) == 2 else "TestPoint"
    return re.sub(r"[^A-Za-z0-9_.-]", "_", p["value"]) + "_" + pre


def sym_geometry(p):
    """Returns (pins, box) with pins = [(num, name, x, y, angle, side)], connection point at (x, y)."""
    pins = p["pins"]
    if len(pins) <= 2 and all(n == nm for n, nm, _ in pins):
        out = [(pins[0][0], pins[0][1], 0, 5.08, 270, "top")]
        if len(pins) == 2:
            out.append((pins[1][0], pins[1][1], 0, -5.08, 90, "bot"))
        return out, (-1.27, 2.54, 1.27, -2.54)
    half = (len(pins) + 1) // 2
    left, right = pins[:half], pins[half:]
    w = 7.62 if max(len(nm) for _, nm, _ in pins) < 8 else 12.7
    h = max(len(left), len(right)) * G
    top = h / 2
    out = []
    for i, (n, nm, _) in enumerate(left):
        y = round((top - G / 2 - i * G) / 1.27) * 1.27
        out.append((n, nm, -w - G, y, 0, "left"))
    for i, (n, nm, _) in enumerate(right):
        y = round((top - G / 2 - i * G) / 1.27) * 1.27
        out.append((n, nm, w + G, y, 180, "right"))
    return out, (-w, top + 1.27, w, -top - 1.27)


def lib_symbol(name, p, prefix=""):
    pins, (x1, y1, x2, y2) = sym_geometry(p)
    ref = re.match(r"[A-Z]+", p["ref"]).group(0)
    f = "(effects (font (size 1.27 1.27)))"
    fh = "(effects (font (size 1.27 1.27)) (hide yes))"
    s = [f"(symbol {q(prefix + name)} (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)",
         f"  (property \"Reference\" {q(ref)} (at 0 {y1 + 1.27:.2f} 0) {f})",
         f"  (property \"Value\" {q(name)} (at 0 {y2 - 1.27:.2f} 0) {f})",
         f"  (property \"Footprint\" \"\" (at 0 0 0) {fh})",
         f"  (property \"Datasheet\" \"\" (at 0 0 0) {fh})",
         f"  (symbol {q(name + '_0_1')} (rectangle (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f}) "
         f"(stroke (width 0.254) (type default)) (fill (type background))))",
         f"  (symbol {q(name + '_1_1')}"]
    for n, nm, x, y, ang, side in pins:
        s.append(f"    (pin passive line (at {x:.2f} {y:.2f} {ang}) (length 2.54) (name {q(nm)} "
                 f"(effects (font (size 1.0 1.0)))) (number {q(n)} (effects (font (size 1.0 1.0)))))")
    s.append("  )")
    s.append(")")
    return "\n".join(s)


def write_lib():
    syms = {}
    for parts in design.BOARDS.values():
        for p in parts:
            syms.setdefault(symbol_key(p), p)
    body = "\n".join(lib_symbol(k, p) for k, p in sorted(syms.items()))
    path = os.path.join(HW, "lib", "tracker.kicad_sym")
    with open(path, "w", encoding="utf8", newline="\n") as fh:
        fh.write('(kicad_symbol_lib (version 20231120) (generator "tracker_gen")\n' + body + "\n)\n")
    return syms


def write_tables(d):
    with open(os.path.join(d, "sym-lib-table"), "w", newline="\n") as fh:
        fh.write('(sym_lib_table\n  (version 7)\n  (lib (name "tracker")(type "KiCad")(uri "${KIPRJMOD}/../lib/tracker.kicad_sym")(options "")(descr "Project symbols"))\n)\n')
    with open(os.path.join(d, "fp-lib-table"), "w", newline="\n") as fh:
        fh.write('(fp_lib_table\n  (version 7)\n  (lib (name "tracker")(type "KiCad")(uri "${KIPRJMOD}/../lib/tracker.pretty")(options "")(descr "Project footprints"))\n)\n')


def write_sch(board, parts, syms):
    d = os.path.join(HW, board)
    os.makedirs(d, exist_ok=True)
    write_tables(d)
    pro = os.path.join(d, board + ".kicad_pro")
    if not os.path.exists(pro):
        with open(pro, "w") as fh:
            json.dump({"meta": {"filename": board + ".kicad_pro", "version": 1}}, fh, indent=2)
    root = uid(board, "root")
    used = sorted({symbol_key(p) for p in parts})
    out = [f'(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0") (uuid {q(root)}) (paper "A2")',
           f'  (title_block (title {q(board + " (generated from hw/gen/design.py)")}))',
           "  (lib_symbols"]
    out += ["    " + l for k in used for l in lib_symbol(k, syms[k], "tracker:").splitlines()]
    out.append("  )")
    # Place symbols in a grid
    col_w, row_h, per_row = 60.96, 40.64, 7
    fnt = "(effects (font (size 1.27 1.27)))"
    hid = "(effects (font (size 1.27 1.27)) (hide yes))"
    for i, p in enumerate(parts):
        pins, (x1, y1, x2, y2) = sym_geometry(p)
        h = y1 - y2
        X = 25.4 + (i % per_row) * col_w
        Y = 25.4 + (i // per_row) * max(row_h, 0) + (0 if h < 30 else 0)
        if len(p["pins"]) > 20:  # big ICs get their own row band
            pass
        X = round(X / G) * G
        Y = round(Y / G) * G
        p["_sch"] = (X, Y)
    # Big ICs would overlap a fixed grid; stack rows by their tallest symbol instead
    y = 25.4
    row = []
    rows = [parts[i:i + per_row] for i in range(0, len(parts), per_row)]
    for r in rows:
        tallest = max(sym_geometry(p)[1][1] - sym_geometry(p)[1][3] for p in r)
        x = 30.48
        for p in r:
            (x1, y1, x2, y2) = sym_geometry(p)[1]
            p["_sch"] = (round(x / G) * G, round((y + y1 + 7.62) / G) * G)
            x += max(col_w, (x2 - x1) + 50.8)
        y += tallest + 30.48
    for p in parts:
        X, Y = p["_sch"]
        su = uid(board, "sym", p["ref"])
        key = symbol_key(p)
        dnp = "yes" if p["dnp"] else "no"
        inbom = "no" if p["dnp"] or p["mpn"] in ("TESTPAD",) or p["mpn"].startswith("PCB trace") or p["mpn"].startswith("TC2030") else "yes"
        (x1, y1, x2, y2) = sym_geometry(p)[1]
        out.append(f'  (symbol (lib_id {q("tracker:" + key)}) (at {X:.2f} {Y:.2f} 0) (unit 1) (exclude_from_sim no) '
                   f'(in_bom {inbom}) (on_board yes) (dnp {dnp}) (uuid {q(su)})')
        out.append(f'    (property "Reference" {q(p["ref"])} (at {X:.2f} {Y - y1 - 1.27:.2f} 0) {fnt})')
        out.append(f'    (property "Value" {q(p["value"])} (at {X:.2f} {Y - y2 + 1.27:.2f} 0) {fnt})')
        fp = p["fp"]
        out.append(f'    (property "Footprint" {q(fp)} (at {X:.2f} {Y:.2f} 0) {hid})')
        out.append(f'    (property "Datasheet" "" (at {X:.2f} {Y:.2f} 0) {hid})')
        out.append(f'    (property "MPN" {q(p["mpn"])} (at {X:.2f} {Y:.2f} 0) {hid})')
        out.append(f'    (property "LCSC" {q(p["lcsc"])} (at {X:.2f} {Y:.2f} 0) {hid})')
        out.append(f'    (property "Description" {q(p["desc"])} (at {X:.2f} {Y:.2f} 0) {hid})')
        for n, _, _ in p["pins"]:
            out.append(f'    (pin {q(n)} (uuid {q(uid(board, "pin", p["ref"], n))}))')
        out.append(f'    (instances (project {q(board)} (path {q("/" + root)} (reference {q(p["ref"])}) (unit 1))))')
        out.append("  )")
        # Labels / no-connects at pin ends
        geo = {n: (x, yy, side) for n, _, x, yy, _, side in sym_geometry(p)[0]}
        for n, _, net in p["pins"]:
            px, py, side = geo[n]
            ax, ay = X + px, Y - py
            if net is None:
                out.append(f'  (no_connect (at {ax:.2f} {ay:.2f}) (uuid {q(uid(board, "nc", p["ref"], n))}))')
                continue
            ang, just = {"left": (180, "right"), "right": (0, "left"), "top": (90, "left"), "bot": (270, "right")}[side]
            out.append(f'  (label {q(net)} (at {ax:.2f} {ay:.2f} {ang}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) '
                       f'(uuid {q(uid(board, "lbl", p["ref"], n))}))')
    out.append('  (sheet_instances (path "/" (page "1")))')
    out.append(")")
    with open(os.path.join(d, board + ".kicad_sch"), "w", encoding="utf8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")


if __name__ == "__main__":
    syms = write_lib()
    for b, parts in design.BOARDS.items():
        write_sch(b, parts, syms)
        print("schematic:", b, len(parts), "parts")

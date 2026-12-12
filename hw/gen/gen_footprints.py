"""Writes the project footprints that KiCad's library does not have, into hw/lib/tracker.pretty.

- Nordic_WLCSP-28_2.48x2.46mm: nRF52805 CAAA. Ball map and pitch from the nRF52805 PS
  ("WLCSP ball assignments, top view" and "Mechanical specifications": e = 0.4 mm, D2 = E2 = 2.0 mm,
  balls 0.197-0.257 mm). Row C sits half a pitch below row B (bottom-view drawing).
  Pads: 0.22 mm NSMD copper, 0.29 mm mask opening (0.11 mm mask bridge, JLCPCB min 0.10 mm).
- BatteryHolder_MPD_BHX1-1025-SM: read from MPD drawing BHX1-1025-SM rev H (10/31/19), "PCB LAYOUT":
  5.0 mm square centre pad (cell negative, ENIG), two 2.5 x 5.1 mm pads, 17.5 mm overall span.
  ** Check against the drawing before ordering: the drawing was read at low resolution. **
- Motor_Pads_2x1.5x2.0: two pads for a wire-lead coin vibration motor.
"""
import os
import uuid

MODEL_ROT_X = -90
OUT = os.path.join(os.path.dirname(__file__), "..", "lib", "tracker.pretty")


def u():
    return str(uuid.uuid4())


def header(name, descr, attr="smd"):
    return [f'(footprint "{name}"', '  (version 20240108)', '  (generator "tracker_gen")', '  (layer "F.Cu")',
            f'  (descr "{descr}")', f'  (attr {attr})',
            f'  (property "Reference" "REF**" (at 0 -2 0) (layer "F.SilkS") (uuid "{u()}") (effects (font (size 0.6 0.6) (thickness 0.1))))',
            f'  (property "Value" "{name}" (at 0 2 0) (layer "F.Fab") (uuid "{u()}") (effects (font (size 0.6 0.6) (thickness 0.1))))']


def rect(layer, x1, y1, x2, y2, w=0.05):
    return f'  (fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width {w}) (type solid)) (fill none) (layer "{layer}") (uuid "{u()}"))'


def write(name, lines):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".kicad_mod"), "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(lines + [")"]) + "\n")


def wlcsp28():
    name = "Nordic_WLCSP-28_2.48x2.46mm"
    balls = {"A": [1, 2, 3, 4, 5, 6], "B": [3, 4, 6], "C": [1], "D": [3, 4, 5, 6], "E": [1, 3, 4],
             "F": [1, 2, 4, 5, 6], "G": [1, 2, 3, 4, 5, 6]}
    rowy = {"A": 0.0, "B": 0.4, "C": 0.6, "D": 0.8, "E": 1.2, "F": 1.6, "G": 2.0}
    L = header(name, "Nordic nRF52805-CAAA WLCSP-28, 2.482x2.464 mm, 0.4 mm pitch, top view (A1 top-left)")
    n = 0
    for row, cols in balls.items():
        for c in cols:
            x = (c - 1) * 0.4 - 1.0
            y = rowy[row] - 1.0
            L.append(f'  (pad "{row}{c}" smd circle (at {x:.3f} {y:.3f}) (size 0.22 0.22) (layers "F.Cu" "F.Paste" "F.Mask") '
                     f'(solder_mask_margin 0.035) (uuid "{u()}"))')
            n += 1
    assert n == 28
    L.append(rect("F.Fab", -1.241, -1.232, 1.241, 1.232, 0.1))
    L.append(rect("F.CrtYd", -1.45, -1.45, 1.45, 1.45))
    L.append(f'  (fp_circle (center -1.5 -1.5) (end -1.4 -1.5) (stroke (width 0.1) (type solid)) (fill solid) (layer "F.SilkS") (uuid "{u()}"))')
    write(name, L)


def bhx1_1025():
    name = "BatteryHolder_MPD_BHX1-1025-SM"
    L = header(name, "MPD BHX1-1025-SM CR1025 holder, SMD. Pads read from MPD drawing rev H; verify before ordering")
    L.append(f'  (pad "2" smd rect (at 0 0) (size 5.0 5.0) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "{u()}"))')
    # The centre pad is the cell's negative contact: no paste (the cell sits on bare ENIG).
    L[-1] = L[-1].replace('"F.Cu" "F.Paste" "F.Mask"', '"F.Cu" "F.Mask"')
    for x in (-7.5, 7.5):
        L.append(f'  (pad "1" smd rect (at {x} 0) (size 2.5 5.1) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "{u()}"))')
    L.append(rect("F.Fab", -6.9, -6.8, 6.9, 6.8, 0.1))
    L.append(f'  (fp_circle (center 0 0) (end 5.0 0) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (uuid "{u()}"))')
    L.append(rect("F.CrtYd", -9.0, -6.9, 9.0, 6.9))
    L.append(f'  (fp_text user "+" (at -7.5 -3.4 0) (layer "F.SilkS") (uuid "{u()}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    # MPD STEP model (downloaded 2026-12-12 from MPD's BHX1-1025-SM page). It is Y-up; rotate into KiCad's Z-up.
    L.append(f'  (model "${{KIPRJMOD}}/../lib/3d/BHX1-1025-SM.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz {MODEL_ROT_X} 0 0)))')
    write(name, L)


def motor_pads():
    name = "Motor_Pads_2x1.5x2.0"
    L = header(name, "Two pads for a coin vibration motor with wire leads (red = +, pad 1)")
    for i, x in ((1, -1.5), (2, 1.5)):
        L.append(f'  (pad "{i}" smd rect (at {x} 0) (size 1.5 2.0) (layers "F.Cu" "F.Mask") (uuid "{u()}"))')
    L.append(rect("F.CrtYd", -2.5, -1.25, 2.5, 1.25))
    L.append(f'  (fp_text user "+" (at -1.5 -1.8 0) (layer "F.SilkS") (uuid "{u()}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    write(name, L)


def aaa_myoung():
    """MYOUNG BH-AAA-A1AJ001 (LCSC C5290189), 1xAAA, through-hole ("DIP 90 deg").
    From MYOUNG drawing MY-CP-0043 (2019-03-27): body 49.50 x 12.90 mm, 2 pins 0.80 mm,
    PCB layout 2 x dia 1.20 mm holes 45.50 mm apart, centred. Spring end = negative.
    Pad 1 (+) at the plain-contact end, pad 2 (-) at the spring end."""
    name = "BatteryHolder_MYOUNG_BH-AAA-A1AJ001"
    L = header(name, "MYOUNG BH-AAA-A1AJ001 1xAAA holder, THT, pins 45.5 mm apart (drawing MY-CP-0043)", attr="through_hole")
    L.append(f'  (pad "1" thru_hole rect (at 22.75 0) (size 2.0 2.0) (drill 1.2) (layers "*.Cu" "*.Mask") (uuid "{u()}"))')
    L.append(f'  (pad "2" thru_hole circle (at -22.75 0) (size 2.0 2.0) (drill 1.2) (layers "*.Cu" "*.Mask") (uuid "{u()}"))')
    L.append(rect("F.Fab", -24.75, -6.45, 24.75, 6.45, 0.1))
    L.append(rect("F.SilkS", -24.85, -6.55, 24.85, 6.55, 0.12))
    L.append(rect("F.CrtYd", -25.1, -6.8, 25.1, 6.8))
    L.append(f'  (fp_text user "+" (at 20.0 -3.5 0) (layer "F.SilkS") (uuid "{u()}") (effects (font (size 1.5 1.5) (thickness 0.2))))')
    L.append(f'  (fp_text user "-" (at -20.0 -3.5 0) (layer "F.SilkS") (uuid "{u()}") (effects (font (size 1.5 1.5) (thickness 0.2))))')
    write(name, L)


def mlt5020():
    """Huawha MLT-5020 (LCSC C94598) magnetic buzzer, 5.0 x 5.0 x 2.0 mm.
    From the Huawha spec (2021-05-27) "Dimension": three 1.5 x 0.8 mm terminals on a 3.5 mm grid,
    top view: + bottom-left, - bottom-right, mounting tab top-left (top-right corner chamfered)."""
    name = "Buzzer_Huawha_MLT-5020"
    L = header(name, "Huawha MLT-5020 SMD magnetic buzzer 5x5x2 mm; pads per Huawha spec 2021-05-27")
    for num, x, y in (("1", -1.75, 1.75), ("2", 1.75, 1.75), ("3", -1.75, -1.75)):
        L.append(f'  (pad "{num}" smd rect (at {x} {y}) (size 1.7 1.0) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "{u()}"))')
    L.append(rect("F.Fab", -2.5, -2.5, 2.5, 2.5, 0.1))
    L.append(rect("F.CrtYd", -2.85, -2.85, 2.85, 2.85))
    L.append(f'  (fp_text user "+" (at -1.75 3.1 0) (layer "F.SilkS") (uuid "{u()}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    write(name, L)


def my1025():
    """MYOUNG MY-1025-01 (LCSC C5457114) CR1025 metal clip, SMD. Drawing WD-CP-0254 (2019-04-09):
    legs 16.10 +-0.35 mm, clip body 10.6 x 8.6 mm, 2.95 mm high; PCB layout 2 x (3.23 x 4.10) mm pads,
    16.70 mm outer span, centred. The clip is + only: the board provides the cell's negative contact.
    Negative pad: 5.6 mm circle, no paste (bare ENIG contact), well inside the cell's 10 mm outline."""
    name = "BatteryHolder_MYOUNG_MY-1025-01"
    L = header(name, "MYOUNG MY-1025-01 CR1025 clip, SMD; pads per drawing WD-CP-0254; centre pad = cell negative")
    for x in (-6.735, 6.735):
        L.append(f'  (pad "1" smd rect (at {x} 0) (size 3.23 4.10) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "{u()}"))')
    L.append(f'  (pad "2" smd circle (at 0 0) (size 5.6 5.6) (layers "F.Cu" "F.Mask") (uuid "{u()}"))')
    L.append(f'  (fp_circle (center 0 0) (end 5.0 0) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (uuid "{u()}"))')
    L.append(rect("F.Fab", -5.3, -4.3, 5.3, 4.3, 0.1))
    L.append(rect("F.CrtYd", -8.6, -5.25, 8.6, 5.25))
    L.append(f'  (fp_text user "+" (at -6.735 -2.8 0) (layer "F.SilkS") (uuid "{u()}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    write(name, L)


if __name__ == "__main__":
    wlcsp28()
    bhx1_1025()
    motor_pads()
    aaa_myoung()
    mlt5020()
    my1025()
    print("footprints written to", os.path.abspath(OUT))

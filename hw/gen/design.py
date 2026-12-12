"""Single source of truth for the tag and base boards.

Each part lists its symbol pins as (pin_number, pin_name, net). Net None = not connected.
The schematic and PCB generators both read this file, so the two always agree.

Sources for the circuits:
- nRF52805 CAAA WLCSP, DC/DC setup: Nordic nRF52805 PS, "Reference circuitry" (Table 2).
- nRF52832 QFAA QFN48, DC/DC setup: Nordic nRF52832 PS, "Reference circuitry" (Figure 2).
- TPS610993 (3.0 V fixed boost): TI TPS61099 datasheet SLVSD88M (pins, L = 1 uH for Vout <= 3.0 V).
- LIS2DH12: ST datasheet DocID025056 Table 2 (pin 5 RES to GND, 100 nF + 10 uF on Vdd).
"""

KI = "C:/Program Files/KiCad/10.0/share/kicad/footprints"
LIB = "tracker"  # project footprint/symbol library name

# Footprints -----------------------------------------------------------------
C0201 = "Capacitor_SMD:C_0201_0603Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
L0201 = "Inductor_SMD:L_0201_0603Metric"
L0402 = "Inductor_SMD:L_0402_1005Metric"
L0603 = "Inductor_SMD:L_0603_1608Metric"
R0402 = "Resistor_SMD:R_0402_1005Metric"
XTAL2016 = "Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm"
XTAL3215 = "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm"
TP = "TestPoint:TestPoint_Pad_D1.0mm"


def P(ref, value, fp, mpn, pins, lcsc="", side="F", dnp=False, desc="", x=0.0, y=0.0, rot=0.0):
    return dict(ref=ref, value=value, fp=fp, mpn=mpn, lcsc=lcsc, pins=pins, side=side,
                dnp=dnp, desc=desc, x=x, y=y, rot=rot)


def two(ref, value, fp, mpn, n1, n2, **kw):
    return P(ref, value, fp, mpn, [("1", "1", n1), ("2", "2", n2)], **kw)


# ============================================================================
# TAG: nRF52805 WLCSP + CR1025, broadcaster only
# Coordinates in mm, board centre = (0, 0). Placement only; routing is done by hand.
# ============================================================================
TAG_DIAMETER = 19.0

TAG = [
    P("U1", "nRF52805-CAAA", f"{LIB}:Nordic_WLCSP-28_2.48x2.46mm", "NRF52805-CAAA-R", lcsc="C1512175",
      desc="BLE SoC, WLCSP28", x=0.0, y=-1.0, pins=[
        ("A1", "XC1", "XC1"), ("A2", "XC2", "XC2"), ("A3", "DEC2", "DEC4"), ("A4", "DEC4", "DEC4"),
        ("A5", "DCC", "DCC"), ("A6", "VDD", "VBAT"),
        ("B3", "VSS", "GND"), ("B4", "VSS", "GND"), ("B6", "DEC1", "DEC1"), ("C1", "VSS_PA", "GND"),
        ("D3", "VSS", "GND"), ("D4", "VSS", "GND"), ("D5", "P0.01/XL2", None), ("D6", "P0.00/XL1", None),
        ("E1", "ANT", "ANT"), ("E3", "VSS", "GND"), ("E4", "VSS", "GND"),
        ("F1", "SWDIO", "SWDIO"), ("F2", "P0.20", None), ("F4", "P0.14", None),
        ("F5", "P0.04/AIN2", None), ("F6", "P0.05/AIN3", None),
        ("G1", "SWDCLK", "SWDCLK"), ("G2", "P0.21/nRESET", "NRESET"), ("G3", "P0.18", None),
        ("G4", "P0.16", None), ("G5", "P0.12", None), ("G6", "VDD", "VBAT")]),
    # 32 MHz crystal (Nordic: 2016, CL = 8 pF, +-40 ppm total) and load caps
    P("X1", "32MHz", XTAL2016, "X201632MKB4SI", lcsc="C718072", desc="32 MHz 8 pF 2016",
      x=2.6, y=-3.2, pins=[("1", "1", "XC1"), ("2", "GND", "GND"), ("3", "3", "XC2"), ("4", "GND", "GND")]),
    two("C1", "12pF", C0201, "CC0201GRNPO9BN120", "XC1", "GND", lcsc="C541243", desc="NP0 +-2%", x=1.2, y=-4.3),
    two("C2", "12pF", C0201, "CC0201GRNPO9BN120", "XC2", "GND", lcsc="C541243", desc="NP0 +-2%", x=4.2, y=-4.3),
    # RF match from Nordic reference: ANT - L1 (series) - C3 (shunt) - L2 (series) - RF
    two("L1", "2.2nH", L0201, "LQP03TN2N2B02D", "ANT", "RF_MID", lcsc="C98041", desc="HF inductor +-5%", x=-2.0, y=0.2),
    two("C3", "1.2pF", C0201, "GJM0335C1H1R2WB01D", "RF_MID", "GND", lcsc="C1864231", desc="C0G", x=-2.8, y=0.9),
    two("L2", "3.3nH", L0201, "LQP03TN3N3B02D", "RF_MID", "RF", lcsc="C98045", desc="HF inductor +-5%", x=-3.6, y=0.2),
    # Antenna tuning pi network (not in Nordic ref; populated as 0R + DNP for tuning)
    two("C20", "DNP", C0402, "TBD (tune)", "RF", "GND", dnp=True, desc="antenna match shunt 1", x=-4.6, y=1.4),
    two("R20", "0R", R0402, "0402WGF0000TCE", "RF", "ANT_FEED", lcsc="C17168", desc="antenna match series", x=-5.4, y=0.2),
    two("C21", "DNP", C0402, "TBD (tune)", "ANT_FEED", "GND", dnp=True, desc="antenna match shunt 2", x=-6.2, y=1.4),
    P("AE1", "2450AT18D0100002E", "RF_Antenna:Johanson_2450AT18x100", "2450AT18D0100002E", lcsc="C17410360",
      desc="2.4 GHz chip antenna (Johanson 2450AT18 family)", x=-6.4, y=-4.6, rot=90,
      pins=[("1", "FEED", "ANT_FEED"), ("2", "NC", None)]),
    # Decoupling (Nordic ref): C4 DEC1, C5 VDD(G6), C7 VDD(A6), C6 DEC4/DEC2, C8 DEC4
    two("C4", "100nF", C0201, "GRM033R61A104KE15D", "DEC1", "GND", lcsc="C76934", desc="X5R", x=1.9, y=-1.0, rot=90),
    two("C5", "100nF", C0201, "GRM033R61A104KE15D", "VBAT", "GND", lcsc="C76934", desc="X5R", x=1.9, y=1.0, rot=90),
    two("C6", "100pF", C0402, "GRM1555C1H101JA01D", "DEC4", "GND", lcsc="C77177", desc="C0G; 0402 because JLCPCB has no 0201 100 pF C0G in stock", x=-0.4, y=-2.9),
    two("C7", "2.2uF", C0402, "GRM155R61A225KE95D", "VBAT", "GND", lcsc="C77002", desc="X5R", x=-1.2, y=-4.1),
    two("C8", "1.0uF", C0402, "GRM155R61A105KE15D", "DEC4", "GND", lcsc="C76999", desc="X5R", x=0.9, y=-2.9),
    # DC/DC (Nordic ref): DCC - L3 10 uH - L4 15 nH - DEC4
    two("L3", "10uH", L0603, "MLZ1608N100LTD25", "DCC", "DCC_L", lcsc="C307750", desc=">=50 mA", x=-0.8, y=-5.6),
    two("L4", "15nH", L0402, "MLG1005S15NJT000", "DCC_L", "DEC4", lcsc="C76763", desc="HF inductor", x=1.6, y=-5.6),
    # Bulk capacitor: carries radio current pulses, which a CR1025 cannot supply directly
    two("C9", "22uF", C0603, "CL10A226MP8NUNE", "VBAT", "GND", lcsc="C86295", desc="X5R 6.3 V, coin cell buffer", x=3.6, y=1.6, rot=90),
    # Coin cell holder on the bottom side
    P("BT1", "CR1025", f"{LIB}:BatteryHolder_MYOUNG_MY-1025-01", "MY-1025-01", lcsc="C5457114",
      desc="CR1025 metal clip (MYOUNG), cell negative on PCB pad, user-replaceable", side="B", x=0.0, y=0.0,
      pins=[("1", "+", "VBAT"), ("2", "-", "GND")]),
    # SWD via Tag-Connect TC2030-IDC-NL (1 VCC, 2 SWDIO, 3 nRESET, 4 SWCLK, 5 GND, 6 SWO; nRF52805 has no SWO).
    # Program with the cell REMOVED: the guide pins pass through the board into the empty holder, and
    # VCC is wired straight to the cell, so external power with a cell fitted would charge it.
    P("J1", "TC2030", "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", "TC2030-IDC-NL",
      desc="programming footprint, no part", x=-8.0, y=4.5,
      pins=[("1", "VCC", "VBAT"), ("2", "SWDIO", "SWDIO"), ("3", "nRESET", "NRESET"),
            ("4", "SWCLK", "SWDCLK"), ("5", "GND", "GND"), ("6", "SWO", None)]),
]

# Rectangular tag (2026-12-12), narrowed for the MY-1025-01 clip: the short side is set by the CR1025
# itself (10 mm) + 0.5 mm each side. Clip legs run along the long axis. The TC2030 sits at the -x end,
# beyond the clip's leg pad; the chip antenna sits at the +x end with a copper-free zone.
TAG_W, TAG_H = 26.0, 11.0           # outline centred on (0, 0)
TAG_ANT_KEEPOUT_X = 8.5             # no copper (except the feed) from here to the +x edge
TAG_PLACE = {
    "U1": (0.0, 0.0, 180), "L1": (2.3, -0.2, 0), "C3": (3.1, 1.3, 90), "L2": (3.9, -0.2, 0),
    "C20": (4.9, 1.5, 90), "R20": (5.8, -0.2, 0), "C21": (6.7, 1.5, 90), "AE1": (11.0, 0.0, 90),
    "X1": (2.6, 3.5, 0), "C1": (0.3, 4.4, 0), "C2": (4.7, 3.4, 90),
    "C4": (-2.0, 0.6, 90), "C5": (-2.0, -1.2, 90), "C6": (0.0, 2.1, 0), "C7": (-3.2, -1.6, 90),
    "C8": (0.0, 3.1, 0), "L3": (-2.9, 2.9, 90), "L4": (-1.6, 2.4, 90), "C9": (-4.4, -1.0, 90),
    # Clip centre: legs span x -8.77..-5.5 and 5.5..7.97 (pads 3.23 wide at +-6.735); cell x -5.4..4.6
    "BT1": (-0.4, 0.0, 0),
    # TC2030 turned 90 deg at the -x end; its guide-pin holes stay left of the clip's leg pad
    "J1": (-11.0, 0.0, 90),
}
for _p in TAG:
    if _p["ref"] in TAG_PLACE:
        _p["x"], _p["y"], _p["rot"] = TAG_PLACE[_p["ref"]]

# ============================================================================
# BASE: nRF52832 QFN48 + 1xAAA + TPS610993 boost, buzzer, motor, accelerometer
# ============================================================================
BASE_W, BASE_H = 62.0, 26.0  # board outline, centre = (0, 0)

_nrf32 = {  # pin: net   (unlisted pins are left unconnected)
    "1": "DEC1", "4": "VBAT_SENSE", "5": "LED", "13": "VDD",
    "14": "BUTTON", "15": "BUZZER", "16": "MOTOR",
    "17": "ACC_CS", "18": "ACC_SCK", "19": "ACC_MOSI", "20": "ACC_MISO",
    "22": "ACC_INT1", "23": "ACC_INT2", "24": "NRESET", "25": "SWDCLK", "26": "SWDIO",
    "30": "ANT", "31": "GND", "32": "DEC2", "33": "DEC3", "34": "XC1", "35": "XC2", "36": "VDD",
    "45": "GND", "46": "DEC4", "47": "DCC", "48": "VDD", "49": "GND",
    "2": "XL1", "3": "XL2", "21": "SWO",
}
_nrf32_names = [
    ("1", "DEC1"), ("2", "P0.00/XL1"), ("3", "P0.01/XL2"), ("4", "P0.02/AIN0"), ("5", "P0.03/AIN1"),
    ("6", "P0.04/AIN2"), ("7", "P0.05/AIN3"), ("8", "P0.06"), ("9", "P0.07"), ("10", "P0.08"),
    ("11", "NFC1/P0.09"), ("12", "NFC2/P0.10"), ("13", "VDD"), ("14", "P0.11"), ("15", "P0.12"),
    ("16", "P0.13"), ("17", "P0.14"), ("18", "P0.15"), ("19", "P0.16"), ("20", "P0.17"),
    ("21", "P0.18/SWO"), ("22", "P0.19"), ("23", "P0.20"), ("24", "P0.21/nRESET"), ("25", "SWDCLK"),
    ("26", "SWDIO"), ("27", "P0.22"), ("28", "P0.23"), ("29", "P0.24"), ("30", "ANT"), ("31", "VSS"),
    ("32", "DEC2"), ("33", "DEC3"), ("34", "XC1"), ("35", "XC2"), ("36", "VDD"), ("37", "P0.25"),
    ("38", "P0.26"), ("39", "P0.27"), ("40", "P0.28/AIN4"), ("41", "P0.29/AIN5"), ("42", "P0.30/AIN6"),
    ("43", "P0.31/AIN7"), ("44", "NC"), ("45", "VSS"), ("46", "DEC4"), ("47", "DCC"), ("48", "VDD"),
    ("49", "EP/VSS")]

BASE = [
    P("U1", "nRF52832-QFAA", "Package_DFN_QFN:QFN-48-1EP_6x6mm_P0.4mm_EP4.6x4.6mm", "NRF52832-QFAA-R",
      lcsc="C77540", desc="BLE SoC, QFN48", x=4.0, y=-2.0,
      pins=[(n, nm, _nrf32.get(n)) for n, nm in _nrf32_names]),
    # Crystals (Nordic ref): X1 32 MHz 8 pF + C1/C2 12 pF; X2 32.768 kHz 9 pF + C11/C12 12 pF
    P("X1", "32MHz", XTAL2016, "X201632MKB4SI", lcsc="C718072", desc="32 MHz 8 pF 2016", x=9.5, y=-7.0,
      pins=[("1", "1", "XC1"), ("2", "GND", "GND"), ("3", "3", "XC2"), ("4", "GND", "GND")]),
    two("C1", "12pF", C0402, "0402CG120J500NT", "XC1", "GND", lcsc="C1547", desc="C0G", x=8.0, y=-8.6),
    two("C2", "12pF", C0402, "0402CG120J500NT", "XC2", "GND", lcsc="C1547", desc="C0G", x=11.0, y=-8.6),
    two("X2", "32.768kHz", XTAL3215, "ABS07-32.768KHZ-7-T", "XL1", "XL2", lcsc="C276424", desc="LF crystal, CL 7 pF (JLCPCB has no 9 pF ABS07)", x=-1.5, y=-7.0),
    two("C11", "10pF", C0402, "CL05C100JB5NNNC", "XL1", "GND", lcsc="C32949", desc="C0G; 10 pF suits the 7 pF crystal (2 x (7 - ~2 pF stray))", x=-3.6, y=-8.4),
    two("C12", "10pF", C0402, "CL05C100JB5NNNC", "XL2", "GND", lcsc="C32949", desc="C0G", x=0.6, y=-8.4),
    # RF (Nordic ref): ANT - C3 shunt 0.8 pF - L1 series 3.9 nH - RF
    two("C3", "0.8pF", C0402, "GJM1555C1HR80WB01D", "ANT", "GND", lcsc="C88902", desc="C0G", x=8.5, y=1.5, rot=90),
    two("L1", "3.9nH", L0402, "LQG15HS3N9S02D", "ANT", "RF", lcsc="C77109", desc="HF inductor", x=10.0, y=0.5),
    two("C20", "DNP", C0402, "TBD (tune)", "RF", "GND", dnp=True, desc="antenna match shunt 1", x=11.5, y=1.5, rot=90),
    two("R20", "0R", R0402, "0402WGF0000TCE", "RF", "ANT_FEED", lcsc="C17168", desc="antenna match series", x=13.0, y=0.5),
    two("C21", "DNP", C0402, "TBD (tune)", "ANT_FEED", "GND", dnp=True, desc="antenna match shunt 2", x=14.5, y=1.5, rot=90),
    P("AE1", "PCB IFA", "RF_Antenna:Texas_SWRA117D_2.4GHz_Left", "PCB trace antenna (TI SWRA117D)",
      desc="no part to buy", x=22.0, y=6.0, pins=[("1", "FEED", "ANT_FEED"), ("2", "GND", "GND")]),
    # Decoupling (Nordic ref)
    two("C4", "100nF", C0402, "CL05B104KO5NNNC", "DEC1", "GND", lcsc="C1525", x=-0.5, y=-3.5, rot=90),
    two("C5", "100nF", C0402, "CL05B104KO5NNNC", "VDD", "GND", lcsc="C1525", x=-0.5, y=1.0, rot=90),
    two("C6", "DNP", C0402, "N.C.", "DEC2", "GND", dnp=True, desc="not mounted in Nordic ref", x=8.5, y=-1.0, rot=90),
    two("C7", "100pF", C0402, "GRM1555C1H101JA01D", "DEC3", "GND", lcsc="C77177", desc="C0G", x=9.5, y=-2.5, rot=90),
    two("C8", "100nF", C0402, "CL05B104KO5NNNC", "VDD", "GND", lcsc="C1525", x=9.5, y=-4.5, rot=90),
    two("C9", "4.7uF", C0603, "GRM188R61E475KE11D", "VDD", "GND", lcsc="C90057", desc="X5R 25 V", x=2.0, y=-6.5),
    two("C10", "1.0uF", C0603, "CL10B105KO8NNNC", "DEC4", "GND", lcsc="C59782", desc="X7R 16 V", x=5.5, y=-7.5),
    two("L2", "10uH", L0603, "MLZ1608N100LTD25", "DCC", "DCC_L", lcsc="C307750", desc=">=50 mA", x=5.0, y=-9.5),
    two("L3", "15nH", L0402, "MLG1005S15NJT000", "DCC_L", "DEC4", lcsc="C76763", desc="HF inductor", x=2.5, y=-9.5),
    # Power: 1xAAA -> MCP1624 boost (JLCPCB stock; TI TPS6109x is not stocked). Microchip DS41420C:
    # SOT-23-6 pins 1 SW, 2 GND, 3 EN, 4 FB, 5 VOUT, 6 VIN; start-up 0.65 V; VFB 1.21 V; L 4.7 uH;
    # CIN >= 4.7 uF, COUT 10-100 uF. EN tied to VIN (EN high > 90 % of VIN). Iq 19 uA typ (PFM).
    P("BT1", "1xAAA", f"{LIB}:BatteryHolder_MYOUNG_BH-AAA-A1AJ001", "BH-AAA-A1AJ001", lcsc="C5290189",
      desc="MYOUNG 1xAAA holder, THT, JLCPCB stock", side="B", x=-5.5, y=0.0,
      pins=[("1", "+", "VBAT"), ("2", "-", "GND")]),
    P("U2", "MCP1624T-I/CHY", "Package_TO_SOT_SMD:SOT-23-6", "MCP1624T-I/CHY", lcsc="C128443",
      desc="boost 0.65 V start, set to 3.0 V by R7/R8", x=-18.0, y=-6.0,
      pins=[("1", "SW", "SW"), ("2", "GND", "GND"), ("3", "EN", "VBAT"), ("4", "FB", "FB"),
            ("5", "VOUT", "VDD"), ("6", "VIN", "VBAT")]),
    two("L5", "4.7uH", "Inductor_SMD:L_1008_2520Metric", "MLP2520S4R7ST0S1", "VBAT", "SW", lcsc="C383386",
        desc="1 A (MCP1624 switch peak 425 mA)", x=-21.5, y=-6.0, rot=90),
    two("R7", "464k", R0402, "0402WGF4643TCE", "VDD", "FB", lcsc="C25789", desc="RTOP: VOUT = 1.21 V x (1 + 464/316) = 2.99 V", x=-20.5, y=-4.0),
    two("R8", "316k", R0402, "0402WGF3163TCE", "FB", "GND", lcsc="C25777", desc="RBOT", x=-20.5, y=-2.6),
    two("C30", "10uF", C0603, "CL10A106KP8NNNC", "VBAT", "GND", lcsc="C19702", desc="boost input", x=-21.5, y=-2.5),
    two("C31", "22uF", C0603, "CL10A226MP8NUNE", "VDD", "GND", lcsc="C86295", desc="boost output (>=20 uF nominal)", x=-15.0, y=-7.5, rot=90),
    two("C32", "22uF", C0603, "CL10A226MP8NUNE", "VDD", "GND", lcsc="C86295", desc="boost output", x=-13.5, y=-7.5, rot=90),
    two("R1", "10k", R0402, "0402WGF1002TCE", "VBAT", "VBAT_SENSE", lcsc="C25744", desc="AAA voltage to AIN0", x=-15.0, y=-3.5),
    # Accelerometer (SPI). Pin 5 RES to GND per ST.
    P("U3", "LIS2DH12TR", f"Package_LGA:LGA-12_2x2mm_P0.5mm", "LIS2DH12TR", lcsc="C110926",
      desc="3-axis accelerometer", x=-6.0, y=-6.5,
      pins=[("1", "SCL/SPC", "ACC_SCK"), ("2", "CS", "ACC_CS"), ("3", "SDO/SA0", "ACC_MISO"),
            ("4", "SDA/SDI", "ACC_MOSI"), ("5", "RES", "GND"), ("6", "GND", "GND"), ("7", "GND", "GND"),
            ("8", "GND", "GND"), ("9", "Vdd", "VDD"), ("10", "Vdd_IO", "VDD"), ("11", "INT2", "ACC_INT2"),
            ("12", "INT1", "ACC_INT1")]),
    two("C33", "100nF", C0402, "CL05B104KO5NNNC", "VDD", "GND", lcsc="C1525", x=-8.0, y=-6.5, rot=90),
    two("C34", "10uF", C0603, "CL10A106KP8NNNC", "VDD", "GND", lcsc="C19702", x=-9.5, y=-6.5, rot=90),
    # Buzzer (magnetic, driven by PWM via low-side MOSFET) with flyback diode
    P("BZ1", "MLT-5020", f"{LIB}:Buzzer_Huawha_MLT-5020", "MLT-5020", lcsc="C94598",
      desc="magnetic buzzer 3 V, 4 kHz, needs PWM", x=-22.0, y=5.5,
      pins=[("1", "+", "VDD"), ("2", "-", "BUZ_N"), ("3", "MNT", None)]),
    P("Q1", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "AO3400A", lcsc="C20917", x=-15.0, y=6.0,
      pins=[("1", "G", "BUZ_G"), ("2", "S", "GND"), ("3", "D", "BUZ_N")]),
    two("D1", "1N4148W", "Diode_SMD:D_SOD-123", "1N4148W", "VDD", "BUZ_N", lcsc="C81598",
        desc="flyback (1=K, 2=A)", x=-15.0, y=9.0),
    two("R2", "1k", R0402, "0402WGF1001TCE", "BUZZER", "BUZ_G", lcsc="C11702", x=-12.5, y=6.0),
    two("R3", "100k", R0402, "0402WGF1003TCE", "BUZ_G", "GND", lcsc="C25741", x=-12.5, y=7.5),
    # Vibration motor (wire leads soldered to pads) with flyback diode
    P("M1", "LCM1027A2445F", f"{LIB}:Motor_Pads_2x1.5x2.0", "LCM1027A2445F", lcsc="C2759984",
      desc="10 mm coin vibration motor, wire leads", x=-8.0, y=9.0,
      pins=[("1", "+", "VDD"), ("2", "-", "MOT_N")]),
    P("Q2", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "AO3400A", lcsc="C20917", x=-4.0, y=6.0,
      pins=[("1", "G", "MOT_G"), ("2", "S", "GND"), ("3", "D", "MOT_N")]),
    two("D2", "1N4148W", "Diode_SMD:D_SOD-123", "1N4148W", "VDD", "MOT_N", lcsc="C81598",
        desc="flyback (1=K, 2=A)", x=-4.0, y=9.0),
    two("R4", "1k", R0402, "0402WGF1001TCE", "MOTOR", "MOT_G", lcsc="C11702", x=-1.5, y=6.0),
    two("R5", "100k", R0402, "0402WGF1003TCE", "MOT_G", "GND", lcsc="C25741", x=-1.5, y=7.5),
    # Button and status LED
    P("SW1", "TS-1187A", "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "TS-1187A-B-A-B", lcsc="C318884",
      x=16.0, y=-7.0, pins=[("1", "1", "BUTTON"), ("2", "2", "GND")]),
    P("D3", "red", "LED_SMD:LED_0603_1608Metric", "KT-0603R", lcsc="C2286", x=16.0, y=-2.0,
      pins=[("1", "K", "LED_K"), ("2", "A", "VDD")]),
    two("R6", "1k", R0402, "0402WGF1001TCE", "LED", "LED_K", lcsc="C11702", x=16.0, y=-0.5),
    # SWD (Tag-Connect TC2030-NL): 1 VCC, 2 SWDIO, 3 nRESET, 4 SWCLK, 5 GND, 6 SWO
    P("J1", "TC2030", "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", "TC2030-IDC-NL",
      desc="programming footprint, no part", x=10.0, y=8.0,
      pins=[("1", "VCC", "VDD"), ("2", "SWDIO", "SWDIO"), ("3", "nRESET", "NRESET"),
            ("4", "SWCLK", "SWDCLK"), ("5", "GND", "GND"), ("6", "SWO", "SWO")]),
]

# Base placement: AAA holder (MYOUNG BH-AAA-A1AJ001, THT, 49.5 mm) on the bottom along the long axis,
# PCB antenna along the +x short edge, nRF + RF chain next to it, power at the -x end.
BASE_ANT_KEEPOUT_X = 25.6  # just right of the IFA feed/ground pads, so the plane reaches the ground pad
BASE_PLACE = {
    "BT1": (-5.5, 0.0, 0), "AE1": (25.3, 0.6, 270),
    "U1": (12.0, -6.0, 0), "C3": (16.3, -4.3, 90), "L1": (16.9, -5.8, 0), "C20": (18.6, -4.3, 90),
    "R20": (19.3, -5.8, 0), "C21": (20.9, -4.3, 90),
    "X1": (18.2, -11.2, 0), "C1": (20.4, -9.6, 0), "C2": (20.4, -11.4, 0),
    "C7": (16.9, -7.0, 0), "C8": (16.9, -9.3, 0), "C6": (18.9, -7.0, 0),
    "C4": (7.4, -8.4, 90), "C5": (8.6, -1.6, 90),
    "L2": (5.3, -11.6, 0), "L3": (11.6, -10.2, 0), "C10": (12.0, -11.6, 0), "C9": (8.4, -10.4, 0),
    "X2": (4.4, -6.2, 90), "C11": (2.6, -8.0, 90), "C12": (2.6, -4.4, 90),
    "U2": (-20.0, -8.0, 0), "L5": (-23.2, -8.0, 90), "C30": (-23.2, -4.4, 0), "C31": (-17.2, -9.6, 90),
    "C32": (-15.8, -9.6, 90), "R1": (-17.2, -5.6, 0),
    "U3": (-8.0, -8.0, 180), "C33": (-10.0, -8.0, 90), "C34": (-11.6, -8.0, 90),
    "BZ1": (-22.0, 6.5, 0), "Q1": (-14.0, 5.0, 0), "D1": (-14.0, 9.4, 0), "R2": (-11.4, 4.6, 0),
    "R3": (-11.4, 6.2, 0),
    "M1": (-5.6, 9.4, 0), "Q2": (-1.6, 5.0, 0), "D2": (-1.6, 9.4, 0), "R4": (1.0, 4.6, 0), "R5": (1.0, 6.2, 0),
    "SW1": (7.0, 9.0, 0), "D3": (12.6, 5.6, 0), "R6": (12.6, 7.2, 0),
    "J1": (16.4, 10.0, 0),
}
for _p in BASE:
    if _p["ref"] in BASE_PLACE:
        _p["x"], _p["y"], _p["rot"] = BASE_PLACE[_p["ref"]]

# Parts the overlap resolver must not move: RF chain and decoupling sit right at their nRF pins.
FIXED = {
    "tag": {"C6", "C8", "X1", "C1", "L4", "L3"},  # DC/DC loop and DEC4 caps tight under the WLCSP
    "base": {"L1", "C3", "C20", "R20", "C21", "C7", "C6", "C8", "X1", "C9", "L3", "C10", "L2", "C4"},
}

BOARDS = {"tag": TAG, "base": BASE}

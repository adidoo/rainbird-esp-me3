"""Generate the Rain Bird ESP-ME3 modular carrier board, v2.1 (KiCad 10).

The board replaces the controller's LNK2 WiFi module and plugs directly into its 5-pin connector (J1).
J4 (male 1x05, wired 1:1 to J1) takes a genuine LNK2 for passive listening: JP1 (bridged solder jumper, cut to
listen) disconnects U2 from J_TX, two LMV331 comparators powered by an isolated Murata NXE1S0505MC read J_TX / J_RX
at high impedance and drive two LTV-357T optos to GPIO2 (J_TX copy) / GPIO3 (J_RX copy).

Run with KiCad's Python:
  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" gen_carte.py [--route]

Board: 66 x 27 mm, 2 layers (bottom strip: 2.54 mm test points). Top side faces the user, bottom side faces the
controller panel. J1 (right-angle female 1x05) is on the BOTTOM side, its
entry face 7 mm beyond the top board edge; pin 1 on the left in top view.
Module: Waveshare ESP32-C6-Zero / ESP32-H2-Zero on two 1x09 sockets, rotated
90 deg (USB-C to the right, antenna to the left). Only the identical row
(5V GND 3V3 GPIO0..5) is connected: GPIO0 = TX, GPIO1 = RX.
"""
import os
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "rainbird_me3_carte"
PCB_PATH = os.path.join(HERE, NAME + ".kicad_pcb")
FPLIB = os.path.expandvars(r"%LOCALAPPDATA%\Programs\KiCad\10.0\share\kicad\footprints")
# Freerouting 1.9.0 (not included): set FREEROUTING to the .jar, or put it next to this script.
FREEROUTING = os.environ.get("FREEROUTING", os.path.join(HERE, "freerouting-1.9.0.jar"))

W, H = 66.0, 27.0          # board size (mm); bottom 3 mm = test-point row
OX, OY = 100.0, 100.0      # board origin in the KiCad sheet
SOCKET_DRILL = 1.0         # module socket hole (tulip strip); change for Mill-Max

board = pcbnew.BOARD()
nets = {}


def mm(x, y):
    return pcbnew.VECTOR2I_MM(OX + x, OY + y)


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def load(lib, name, ref, value):
    fp = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), name)
    if fp is None:
        raise SystemExit("footprint not found: %s:%s" % (lib, name))
    fp.SetReference(ref)
    fp.SetValue(value)
    board.Add(fp)
    return fp


def pads(fp):
    d = {}
    for p in fp.Pads():
        d.setdefault(p.GetNumber(), []).append(p)
    return d


def connect(fp, mapping):
    pd = pads(fp)
    for num, netname in mapping.items():
        for p in pd[str(num)]:
            p.SetNet(net(netname))


def pad_xy(p):
    v = p.GetPosition()
    return pcbnew.ToMM(v.x) - OX, pcbnew.ToMM(v.y) - OY


def place(fp, x, y, angle=0.0, bottom=False):
    fp.SetPosition(mm(x, y))
    if bottom:
        try:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        except Exception:
            fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(angle)


def move_pad_to(fp, padnum, x, y):
    """Translate fp so that pad `padnum` lands on (x, y)."""
    px, py = pad_xy(pads(fp)[str(padnum)][0])
    pos = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(pos.x + pcbnew.FromMM(x - px), pos.y + pcbnew.FromMM(y - py)))


def line(layer, x1, y1, x2, y2, width=0.12, parent=None):
    s = pcbnew.PCB_SHAPE(parent or board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(mm(x1, y1))
    s.SetEnd(mm(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(pcbnew.FromMM(width))
    (parent or board).Add(s)
    return s


def rect(layer, x1, y1, x2, y2, width=0.12, parent=None):
    for a, b, c, d in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        line(layer, a, b, c, d, width, parent)


def text(layer, s, x, y, size=1.0, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(mm(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I_MM(size, size))
    t.SetTextThickness(pcbnew.FromMM(size * 0.15))
    if mirror:
        t.SetMirrored(True)
    board.Add(t)



def import_ses(path):
    """Minimal Specctra session reader (pcbnew.ImportSpecctraSES fails outside the editor)."""
    import re
    toks = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', open(path, encoding="utf-8").read())
    pos = 0

    def parse():
        nonlocal pos
        tok = toks[pos]; pos += 1
        if tok == "(":
            lst = []
            while toks[pos] != ")":
                lst.append(parse())
            pos += 1
            return lst
        return tok.strip('"')

    tree = parse()
    res = 10.0  # units per um
    def find(node, key):
        out = []
        if isinstance(node, list):
            if node and node[0] == key:
                out.append(node)
            for n in node:
                out += find(n, key)
        return out
    for r in find(tree, "resolution"):
        res = float(r[2])
    k = 1000.0 * res  # units per mm
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
    nt = nv = 0
    for n in find(tree, "network_out")[0][1:]:
        if n[0] != "net":
            continue
        ni = net(n[1])
        for item in n[2:]:
            if item[0] == "wire":
                path = item[1]
                layer, width, xy = path[1], float(path[2]) / k, [float(v) / k for v in path[3:]]
                pts = [(xy[i], -xy[i + 1]) for i in range(0, len(xy), 2)]
                for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                    tr = pcbnew.PCB_TRACK(board)
                    tr.SetStart(pcbnew.VECTOR2I_MM(x1, y1)); tr.SetEnd(pcbnew.VECTOR2I_MM(x2, y2))
                    tr.SetWidth(pcbnew.FromMM(width)); tr.SetLayer(layers[layer]); tr.SetNet(ni)
                    board.Add(tr); nt += 1
            elif item[0] == "via":
                m = re.search(r"_(\d+):(\d+)_um", item[1])
                dia, drill = (int(m.group(1)) / 1000, int(m.group(2)) / 1000) if m else (0.8, 0.4)
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(pcbnew.VECTOR2I_MM(float(item[2]) / k, -float(item[3]) / k))
                v.SetWidth(pcbnew.FromMM(dia)); v.SetDrill(pcbnew.FromMM(drill)); v.SetNet(ni)
                board.Add(v); nv += 1
    print("SES: %d segments, %d vias" % (nt, nv))


# ---------------------------------------------------------------- outline
rect(pcbnew.Edge_Cuts, 0, 0, W, H, 0.1)

# ---------------------------------------------------------------- J1 (bottom)
J1_OVERHANG = 7.0            # J1 entry face 7 mm beyond the top edge (5 mm beyond the box wall)
J1_Y = 10.03 - J1_OVERHANG   # pin row
J1_X1 = W / 2 - 5.08         # pin 1 (left in top view)
j1 = load("Connector_PinSocket_2.54mm", "PinSocket_1x05_P2.54mm_Horizontal", "J1", "Rain Bird 5 broches")
ok = False
for ang in (0, 90, 180, 270):
    place(j1, 30, 30, ang, bottom=True) if not ok else None
    pd = pads(j1)
    x1, y1 = pad_xy(pd["1"][0])
    x5, y5 = pad_xy(pd["5"][0])
    bb = j1.GetCourtyard(pcbnew.B_CrtYd).BBox() if hasattr(j1, "GetCourtyard") else j1.GetBoundingBox(False, False)
    top = pcbnew.ToMM(bb.GetTop()) - OY
    if abs(y1 - y5) < 0.01 and x1 < x5 and top < y1 - 5:
        ok = True
        break
    board.Remove(j1)
    j1 = load("Connector_PinSocket_2.54mm", "PinSocket_1x05_P2.54mm_Horizontal", "J1", "Rain Bird 5 broches")
if not ok:
    raise SystemExit("J1 orientation not found")
move_pad_to(j1, 1, J1_X1, J1_Y)
connect(j1, {1: "AC1", 2: "J_TX", 3: "J_COM", 4: "J_RX", 5: "AC2"})

# ---------------------------------------------------------------- module sockets
XM, YM = 12.6, 12.0          # module centre (rows at YM -/+ 7.62)
top_row = ["GPIO5", "GPIO4", "GPIO3", "GPIO2", "GPIO1", "GPIO0", "3V3", "GND", "5V"]  # left -> right
used = {"GPIO0": "GPIO0_TX", "GPIO1": "GPIO1_RX", "GPIO2": "GPIO2_LTX", "GPIO3": "GPIO3_LRX",
        "3V3": "3V3", "GND": "GND", "5V": "5V"}
for ref, ry, names in (("J2", YM - 7.62, top_row), ("J3", YM + 7.62, None)):
    s = load("Connector_PinSocket_2.54mm", "PinSocket_1x09_P2.54mm_Vertical", ref,
             "Module Zero rangée gauche" if names else "Module Zero rangée droite (non connectée)")
    place(s, 30, 30, 90)
    p1 = pads(s)["1"][0]
    p9 = pads(s)["9"][0]
    if pad_xy(p1)[0] > pad_xy(p9)[0]:
        move_pad_to(s, 9, XM - 10.16, ry)
    else:
        move_pad_to(s, 1, XM - 10.16, ry)
    for p in s.Pads():
        p.SetDrillSize(pcbnew.VECTOR2I_MM(SOCKET_DRILL, SOCKET_DRILL))
        if names:
            k = round((pad_xy(p)[0] - (XM - 10.16)) / 2.54)
            fn = names[k]
            if fn in used:
                p.SetNet(net(used[fn]))

# module outline (silk + courtyard) as a footprint so DRC keeps parts out
mod = pcbnew.FOOTPRINT(board)
mod.SetReference("M1")
mod.SetValue("ESP32-C6-Zero / H2-Zero")
board.Add(mod)
mod.SetPosition(mm(XM, YM))
rect(pcbnew.F_SilkS, XM - 11.75, YM - 9.0, XM + 11.75, YM + 9.0, 0.15, mod)
# no courtyard: the listening section lives UNDER the module (≈ 5.5 mm free with tulip sockets)
rect(pcbnew.F_SilkS, XM + 11.75, YM - 4.5, XM + 13.35, YM + 4.5, 0.15, mod)   # USB-C overhang
mod.Reference().SetVisible(False)
mod.Value().SetVisible(False)

# ---------------------------------------------------------------- optocouplers
def opto(ref, value, prog_pins, x):
    """prog_pins = pad numbers on the programmer side (placed toward J1, i.e. up)."""
    for ang in (0, 90, 180, 270):
        u = load("Package_SO", "SO-4_4.4x3.6mm_P2.54mm", ref, value)  # LTV-357T (21/11: HXY PC817 SMD-4P did not fit SMDIP-4)
        place(u, x, 16.3, ang)
        pd = pads(u)
        up = sum(pad_xy(pd[str(n)][0])[1] for n in prog_pins) / 2
        dn = sum(pad_xy(pd[str(n)][0])[1] for n in (set((1, 2, 3, 4)) - set(prog_pins))) / 2
        xs = [pad_xy(p)[0] for p in u.Pads()]
        if up < dn - 3 and max(xs) - min(xs) < 4:
            return u
        board.Remove(u)
    raise SystemExit("opto orientation not found")

u2 = opto("U2", "LTV-357T (réception)", (1, 2), 29.4)
connect(u2, {1: "J_TX_U2", 2: "J_COM", 3: "GPIO1_RX", 4: "3V3"})
# JP1: bridged by default (replacement mode); cut it to listen with a LNK2 on J4
jp1 = load("Jumper", "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm", "JP1", "Écoute : couper")
place(jp1, 29.4, 13.6, 0, bottom=True)
connect(jp1, {1: "J_TX", 2: "J_TX_U2"})
u3 = opto("U3", "LTV-357T (émission)", (3, 4), 35.8)
connect(u3, {1: "TX_LED", 2: "GPIO0_TX", 3: "J_COM", 4: "J_RX"})

r_rx = load("Resistor_SMD", "R_0603_1608Metric", "R2", "1k")
place(r_rx, 25.4, 3.2, 90)
connect(r_rx, {1: "GPIO1_RX", 2: "GND"})
r_tx = load("Resistor_SMD", "R_0603_1608Metric", "R1", "220")
place(r_tx, 40.0, 19.0, 90)
connect(r_tx, {1: "3V3", 2: "TX_LED"})

# ---------------------------------------------------------------- listening section (under the module)
iso = load("Converter_DCDC", "Converter_DCDC_Murata_NXExSxxxxMC_SMD", "U5", "NXE1S0505MC")
place(iso, 8.0, 12.0, 90)
bb = iso.GetCourtyard(pcbnew.F_CrtYd).BBox()
dx = 1.0 - (pcbnew.ToMM(bb.GetLeft()) - OX)
dy = 12.0 - (pcbnew.ToMM(bb.GetTop() + bb.GetBottom()) / 2 - OY)
pos = iso.GetPosition()
iso.SetPosition(pcbnew.VECTOR2I(pos.x + pcbnew.FromMM(dx), pos.y + pcbnew.FromMM(dy)))
connect(iso, {1: "GND", 3: "5V", 7: "J_COM", 8: "VISO"})
for ref, x, comp, emit in (("U7", 16.6, "CMP_TX", "GPIO2_LTX"), ("U8", 20.9, "CMP_RX", "GPIO3_LRX")):
    u = load("Package_SO", "SO-4_4.4x3.6mm_P2.54mm", ref, "LTV-357T")
    place(u, x, 10.2, 90)
    connect(u, {1: "LED_" + comp, 2: comp, 3: emit, 4: "3V3"})
for ref, x, inp, refnet, out in (("U9", 16.6, "IN_TX", "REF_TX", "CMP_TX"), ("U10", 20.9, "IN_RX", "REF_RX", "CMP_RX")):
    c = load("Package_TO_SOT_SMD", "SOT-23-5", ref, "LMV331")
    place(c, x, 16.6, 0)
    # LMV331: 1 IN+, 2 V-, 3 IN-, 4 OUT, 5 V+ ; output low (LED on) when the line is high
    connect(c, {1: refnet, 2: "J_COM", 3: inp, 4: out, 5: "VISO"})
# passives on the BOTTOM side under the module (≈ 1.3 mm free under the board)
# (ref, value, net pad 1, net pad 2, x, y, angle) — placed next to the pins they serve
BOT = [
    ("C8", "1µ", "5V", "GND", 5.1, 17.6, 0),             # U5 input (pins 1/3)
    ("C9", "1µ", "VISO", "J_COM", 11.45, 12.0, 90),       # U5 output (pins 8/7)
    ("C10", "100n", "VISO", "J_COM", 16.6, 16.6, 0),      # U9 supply
    ("R6", "82k", "VISO", "REF_TX", 13.4, 14.8, 0),       # 0,54 V
    ("R7", "10k", "REF_TX", "J_COM", 13.4, 16.6, 0),
    ("R13", "22k", "VISO", "REF_RX", 23.5, 14.3, 90),     # 1,56 V
    ("R14", "10k", "REF_RX", "J_COM", 23.5, 17.3, 90),
    ("R5", "100k", "IN_TX", "J_TX", 25.6, 13.6, 90),
    ("R12", "100k", "IN_RX", "J_RX", 25.6, 16.6, 90),
    ("R9", "680", "VISO", "LED_CMP_TX", 16.6, 11.6, 0),
    ("R16", "680", "VISO", "LED_CMP_RX", 20.9, 11.6, 0),
    ("R10", "1k", "GPIO2_LTX", "GND", 16.6, 8.6, 0),
    ("R15", "1k", "GPIO3_LRX", "GND", 20.9, 8.6, 0),
]
for ref, val, a, b, x, y, ang in BOT:
    kind = "Capacitor_SMD" if ref.startswith("C") else "Resistor_SMD"
    fpn = "C_0603_1608Metric" if ref.startswith("C") else "R_0603_1608Metric"
    f = load(kind, fpn, ref, val)
    place(f, x, y, ang, bottom=True)
    connect(f, {1: a, 2: b})

# ---------------------------------------------------------------- power
# column A: fuse, bridge, TVS, input capacitors
f1 = load("Fuse", "Fuse_1812_4532Metric", "F1", "PTC 0,2 A 60 V")
place(f1, 44.2, 2.4, 0)
connect(f1, {1: "AC1", 2: "AC1F"})
br = load("Package_TO_SOT_SMD", "TO-269AA", "D1", "MB10S")
place(br, 44.2, 7.6, 0)
connect(br, {1: "AC1F", 2: "AC2", 3: "VIN", 4: "GND"})
tvs = load("Diode_SMD", "D_SMA", "D2", "SMAJ58A")
place(tvs, 44.2, 12.6, 0)
connect(tvs, {1: "VIN", 2: "GND"})
for i, (x, y) in enumerate(((44.2, 16.6), (44.2, 20.8), (52.2, 21.4))):
    c = load("Capacitor_SMD", "C_1210_3225Metric", "C%d" % (1 + i), "10µ 100V X7S")
    place(c, x, y, 0)
    connect(c, {1: "VIN", 2: "GND"})
# column B: regulator and feedback network
reg = load("Package_TO_SOT_SMD", "TO-252-5_TabPin3", "U1", "XL7015E1")
place(reg, 52.2, 5.5, 90)
connect(reg, {1: "VIN", 2: "SW", 3: "GND", 4: "FB", 5: "GND"})
cff = load("Capacitor_SMD", "C_0805_2012Metric", "C6", "33n")
place(cff, 52.2, 13.3, 0)
connect(cff, {1: "V5R", 2: "FB"})
rfb_h = load("Resistor_SMD", "R_0805_2012Metric", "R3", "10k 1%")
place(rfb_h, 52.2, 15.4, 0)
connect(rfb_h, {1: "V5R", 2: "FB"})
rfb_l = load("Resistor_SMD", "R_0805_2012Metric", "R4", "3k 1%")
place(rfb_l, 52.2, 17.5, 0)
connect(rfb_l, {1: "FB", 2: "GND"})
# column C: inductor, catch diode, output capacitor
ind = load("Inductor_SMD", "L_Sunlord_SWPA8040S", "L1", "100µH 1A")
place(ind, 61.4, 5.4, 0)
connect(ind, {1: "SW", 2: "V5R"})
dsw = load("Diode_SMD", "D_SMA", "D3", "SS210")
place(dsw, 59.3, 12.3, 180)
connect(dsw, {1: "SW", 2: "GND"})
cout = load("Capacitor_SMD", "CP_Elec_6.3x5.4", "C5", "100µ 16V")
place(cout, 60.6, 19.6, 0)
connect(cout, {1: "V5R", 2: "GND"})
# 5 V into the module through a Schottky (H2-Zero has no VBUS diode)
dout = load("Diode_SMD", "D_SOD-123", "D4", "B5819W")
place(dout, 28.6, 5.8, 0)     # clear of J1's pads
connect(dout, {1: "5V", 2: "V5R"})
c3v = load("Capacitor_SMD", "C_0805_2012Metric", "C7", "10µ")
place(c3v, 27.6, 8.9, 0)     # clear of J1's pads
connect(c3v, {1: "5V", 2: "GND"})

# ---------------------------------------------------------------- test points (2.54 mm)
TP_Y = 25.5
TP_GROUPS = [
    ("TP1", 3.0, [("GND", "GND"), ("5V", "5V"), ("3V3", "3V3"), ("TX", "GPIO0_TX"), ("RX", "GPIO1_RX")]),
    ("J4", 28.0, [("AC", "AC1"), ("TX", "J_TX"), ("COM", "J_COM"), ("RX", "J_RX"), ("AC", "AC2")]),
    ("TP3", 46.0, [("VIN", "VIN"), ("GND", "GND"), ("5V4", "V5R")]),
]
for ref, x0, pins in TP_GROUPS:
    n = len(pins)
    tp = load("Connector_PinHeader_2.54mm", "PinHeader_1x%02d_P2.54mm_Vertical" % n, ref,
              "LNK2 (écoute) / points de test PROG" if ref == "J4" else "Points de test")
    place(tp, 30, 30, 90)
    ordered = sorted(tp.Pads(), key=lambda p: pad_xy(p)[0])
    first = ordered[0].GetNumber()
    move_pad_to(tp, first, x0, TP_Y)
    for p in tp.Pads():
        k = round((pad_xy(p)[0] - x0) / 2.54)
        label, netname = pins[k]
        p.SetNet(net(netname))
        text(pcbnew.F_SilkS, label, x0 + 2.54 * k, TP_Y - 1.75, 0.8)
    tp.Reference().SetVisible(False)
    tp.Value().SetVisible(False)
text(pcbnew.F_SilkS, "ESP", 16.4, TP_Y, 0.8)
text(pcbnew.F_SilkS, "LNK2", 41.6, TP_Y, 0.8)

# ---------------------------------------------------------------- silkscreen
text(pcbnew.F_SilkS, "ESP-ME3 v2.1", 35.0, 8.4, 0.8)
text(pcbnew.B_SilkS, "J1 : 1=AC 2=TX 3=COM 4=RX 5=AC", 33.5, 21.6, 0.8, mirror=True)
text(pcbnew.B_SilkS, "JP1 : couper = écoute", 33.5, 16.4, 0.8, mirror=True)
text(pcbnew.F_SilkS, "1", J1_X1 - 1.7, J1_Y, 0.8)

# ---------------------------------------------------------------- rules
bds = board.GetDesignSettings()
try:
    nc = bds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(pcbnew.FromMM(0.3))
    nc.SetClearance(pcbnew.FromMM(0.2))
    nc.SetViaDiameter(pcbnew.FromMM(0.8))
    nc.SetViaDrill(pcbnew.FromMM(0.4))
except Exception as e:
    print("netclass:", e)
bds.SetCopperLayerCount(2)
bds.m_CopperEdgeClearance = pcbnew.FromMM(0.3)   # JLCPCB: 0.3 mm min for a milled outline

for fp in board.GetFootprints():
    try:
        bb = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd).BBox()
        print("CRT %-4s x %.2f..%.2f  y %.2f..%.2f" % (fp.GetReference(), pcbnew.ToMM(bb.GetLeft())-OX, pcbnew.ToMM(bb.GetRight())-OX, pcbnew.ToMM(bb.GetTop())-OY, pcbnew.ToMM(bb.GetBottom())-OY))
    except Exception as e:
        print("CRT", fp.GetReference(), e)
board.Save(PCB_PATH)
print("saved", PCB_PATH, "nets:", len(nets))

if "--route" in sys.argv or "--import" in sys.argv:
    dsn = os.path.join(HERE, NAME + ".dsn")
    ses = os.path.join(HERE, NAME + ".ses")
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        raise SystemExit("DSN export failed")
if "--route" in sys.argv:
    # Freerouting 2.5.0 CLI crashes (GraalVM serialization bug): use the 1.9.0 jar
    subprocess.run(["java", "-jar", FREEROUTING, "-de", dsn, "-do", ses, "-mp", "100"], check=True)
if "--route" in sys.argv or "--import" in sys.argv:
    # --import: reuse an existing .ses (same placement, routed separately)
    import_ses(ses)
    # ground pours on both layers
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(net("GND"))
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
            ol.Append(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(PCB_PATH)
    print("routed and saved")

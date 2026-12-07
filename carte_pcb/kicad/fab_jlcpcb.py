"""JLCPCB placement file (CPL) from KiCad's pos export, and Gerber zip.

Input : ../fab/pos_kicad.csv, ../fab/gerber/*, ../fab/nomenclature_jlcpcb.csv
Output: ../fab/cpl_jlcpcb.csv, ../fab/gerber_jlcpcb_v21.zip
Rotation offsets: usual KiCad -> JLCPCB corrections (JLC orientation reference differs for some packages).
They MUST be checked in JLCPCB's placement preview before ordering.
"""
import csv
import os
import re
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
FAB = os.path.join(HERE, "..", "fab")

OFFSETS = [  # (regex on footprint name, degrees added)
    # SOT-23-5 (U9/U10 LMV331): no offset. JLC corrected our 180° on 24/11/2026 (pin 1 of the model on pad 1 at 0°).
    (r"^TO-269AA", 180),  # D1 MB10S C2488: at 0° the JLC model puts +/- on the AC pads (left); 180° puts + on VIN
    # (bottom right) and - on GND (top right). Checked in the JLC viewer on 23/11/2026 (the 21/11 "no offset" was wrong).
    (r"^Converter_DCDC_Murata_NXE", 270),  # JLC model is drawn 90° clockwise of KiCad (checked in viewer 19/11)
]

# JLC places the body centre; KiCad's origin is not the body centre for some footprints
# (U1 TO-252: 0.85 mm toward the leads, U5 Murata: 1.27 mm). Use the centre of the F.Fab/B.Fab outline.
import pcbnew  # noqa: E402  (run with KiCad's python)
_board = pcbnew.LoadBoard(os.path.join(HERE, "rainbird_me3_carte.kicad_pcb"))
SHIFT = {}  # ref -> (dx, dy) in mm, board frame (y down)
for _fp in _board.GetFootprints():
    _lay = pcbnew.B_Fab if _fp.IsFlipped() else pcbnew.F_Fab
    _xs, _ys = [], []
    for _it in _fp.GraphicalItems():
        if _it.GetLayer() == _lay and _it.GetClass() == "PCB_SHAPE":
            _bb = _it.GetBoundingBox()
            _xs += [pcbnew.ToMM(_bb.GetLeft()), pcbnew.ToMM(_bb.GetRight())]
            _ys += [pcbnew.ToMM(_bb.GetTop()), pcbnew.ToMM(_bb.GetBottom())]
    if _xs:
        _ox, _oy = pcbnew.ToMM(_fp.GetPosition())
        _dx, _dy = (min(_xs) + max(_xs)) / 2 - _ox, (min(_ys) + max(_ys)) / 2 - _oy
        if abs(_dx) > 0.05 or abs(_dy) > 0.05:
            SHIFT[_fp.GetReference()] = (_dx, _dy)

smd_refs = set()
with open(os.path.join(FAB, "nomenclature_jlcpcb.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f):
        smd_refs.update(row["Designator"].split(","))

rows = []
with open(os.path.join(FAB, "pos_kicad.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["Ref"] not in smd_refs:
            continue
        rot = float(r["Rot"])
        for pat, off in OFFSETS:
            if re.match(pat, r["Package"]):
                rot += off
        rot %= 360
        dx, dy = SHIFT.get(r["Ref"], (0.0, 0.0))  # pos file Y is negated (Y up)
        rows.append([r["Ref"], "%.4fmm" % (float(r["PosX"]) + dx), "%.4fmm" % (float(r["PosY"]) - dy),
                     "Top" if r["Side"] == "top" else "Bottom", "%g" % rot])

missing = smd_refs - {r[0] for r in rows}
with open(os.path.join(FAB, "cpl_jlcpcb.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    w.writerows(sorted(rows, key=lambda x: (x[3], x[0])))
print("décalage origine -> centre du boîtier :", {k: (round(v[0], 2), round(v[1], 2)) for k, v in SHIFT.items() if k in smd_refs})
print("CPL: %d composants (%d dessus, %d dessous), manquants: %s"
      % (len(rows), sum(r[3] == "Top" for r in rows), sum(r[3] == "Bottom" for r in rows), sorted(missing) or "aucun"))

gdir = os.path.join(FAB, "gerber")
with zipfile.ZipFile(os.path.join(FAB, "gerber_jlcpcb_v21.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for n in sorted(os.listdir(gdir)):
        if n.endswith((".gbr", ".gbrjob")) and "drl_map" in n or n.endswith(".gbrjob"):
            continue  # drill maps and job file are not needed by JLC
        z.write(os.path.join(gdir, n), n)
    print("zip:", ", ".join(z.namelist()))

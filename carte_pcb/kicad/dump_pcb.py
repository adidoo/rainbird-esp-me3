import pcbnew, json, sys
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
out = {"fps": [], "edge": [], "silk": {"F": [], "B": []}}
for fp in b.GetFootprints():
    pads = []
    for p in fp.Pads():
        pos = p.GetPosition(); sz = p.GetSize()
        pads.append({"n": p.GetNumber(), "x": mm(pos.x), "y": mm(pos.y), "w": mm(sz.x), "h": mm(sz.y),
                     "rot": p.GetOrientation().AsDegrees(), "shape": int(p.GetShape()),
                     "tht": p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH, "drill": mm(p.GetDrillSize().x),
                     "net": p.GetNetname()})
    bb = fp.GetCourtyard(fp.GetLayer()).BBox() if False else None
    bbox = fp.GetBoundingBox(False)
    out["fps"].append({"ref": fp.GetReference(), "val": fp.GetValue(), "lib": str(fp.GetFPID().GetLibItemName()),
        "side": "B" if fp.IsFlipped() else "F", "x": mm(fp.GetPosition().x), "y": mm(fp.GetPosition().y),
        "rot": fp.GetOrientation().AsDegrees(), "attr": fp.GetAttributes(),
        "bbox": [mm(bbox.GetX()), mm(bbox.GetY()), mm(bbox.GetWidth()), mm(bbox.GetHeight())], "pads": pads})
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        s, e = d.GetStart(), d.GetEnd()
        out["edge"].append({"t": d.ShowShape(), "x1": mm(s.x), "y1": mm(s.y), "x2": mm(e.x), "y2": mm(e.y)})
    if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and d.GetClass() in ("PCB_TEXT",):
        out["silk"]["F" if d.GetLayer()==pcbnew.F_SilkS else "B"].append({"txt": d.GetText(), "x": mm(d.GetPosition().x), "y": mm(d.GetPosition().y)})
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(len(out["fps"]), "fps")

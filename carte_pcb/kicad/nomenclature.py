"""BOM of the v2.1 carrier board: LCSC references checked on lcsc.com on 19/11/2026.

Writes  ../fab/nomenclature_jlcpcb.csv  (Comment, Designator, Footprint, LCSC)
        ../fab/nomenclature.md, nomenclature_FR.md  (readable list with prices, English / French)
and stores the value + LCSC field in the .kicad_pcb (tracks untouched).
Run with KiCad's python:  "$LOCALAPPDATA/Programs/KiCad/10.0/bin/python.exe" nomenclature.py
"""
import csv
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "rainbird_me3_carte.kicad_pcb")
FAB = os.path.join(HERE, "..", "fab")

# (refs, value, LCSC, part, JLC class B=basic E=extended, unit $ at min qty, LCSC min qty, assembly, note)
# assembly: "SMD top", "SMD bottom", "hand" (hand soldered)
BOM = [
    ("U1", "XL7015E1", "C73013", "XLSEMI XL7015E1 TO-252-5", "E", 0.5015, 1, "SMD top", ""),
    ("U5", "NXE1S0505MC", "C7321470", "Murata NXE1S0505MC-R13", "E", 7.9302, 1, "SMD top", "only 15 in stock"),
    ("U2 U3 U7 U8", "LTV-357T-C", "C119091", "Liteon LTV-357T-C SO-4", "E", 0.0677, 10, "SMD top", "CTR 200-400 %"),
    ("U9 U10", "LMV331IDBVR", "C34731", "TI LMV331IDBVR SOT-23-5", "E", 0.114, 5, "SMD top", ""),
    ("D1", "MB10S", "C2488", "MDD MB10S (MBS)", "B", 0.0272, 20, "SMD top", "replaces MB6S: same package, 1000 V, Basic part"),
    ("D2", "SMAJ58A", "C2980408", "Goodwork SMAJ58A SMA", "E", 0.0329, 20, "SMD top", ""),
    ("D3", "SS210", "C14996", "SS210 SMA 100 V 2 A", "B", 0.0327, 50, "SMD top", "replaces SS110: same package, Basic part"),
    ("D4", "B5819W", "C2943878", "Goodwork B5819W SOD-123", "E", 0.018, 50, "SMD top", ""),
    ("F1", "PTC 0.2 A 60 V", "C20608683", "LUTE 1812L020/60GR", "E", 0.0449, 10, "SMD top", ""),
    ("L1", "100µH 1A", "C341083", "YNR8040-101M 8×8 mm shielded", "E", 0.1435, 5, "SMD top", "replaces Sunlord SWPA8040S (not at LCSC): same 8040 footprint"),
    ("C1 C2 C3", "10µ 100V X7S", "C576517", "Murata GRM32EC72A106KE05L 1210", "E", 0.7718, 1, "SMD top", ""),
    ("C5", "100µ 16V", "C7469977", "FVH016ADA101M0654 6.3×5.4", "E", 0.0367, 20, "SMD top", ""),
    ("C6", "33n 100V", "C20416446", "TCC0805X7R333K101FT 0805", "E", 0.0141, 10, "SMD top", ""),
    ("C7", "10µ 25V", "C15850", "Samsung CL21A106KAYNNNE 0805", "B", 0.0314, 20, "SMD top", ""),
    ("R1", "220", "C22962", "0603WAF2200T5E", "B", 0.0019, 100, "SMD top", ""),
    ("R2", "1k", "C21190", "0603WAF1001T5E", "B", 0.0017, 100, "SMD top", ""),
    ("R3", "10k 1%", "C17414", "0805W8F1002T5E", "B", 0.0034, 100, "SMD top", ""),
    ("R4", "3k 1%", "C17661", "0805W8F3001T5E", "B", 0.0039, 100, "SMD top", ""),
    ("C8 C9", "1µ 25V", "C29936", "Samsung CL10B105KA8NNNC 0603", "E", 0.0108, 10, "SMD bottom", "Basic part C15849 out of stock"),
    ("C10", "100n", "C1590", "Samsung CL10B104KA8NNNC 25 V", "B", 0.0085, 50, "SMD bottom", "Yageo C14663 out of stock on 19/11/2026"),
    ("R5 R12", "100k", "C25803", "0603WAF1003T5E", "B", 0.003, 100, "SMD bottom", ""),
    ("R6", "82k", "C23254", "0603WAF8202T5E", "B", 0.0028, 100, "SMD bottom", ""),
    ("R7 R14", "10k", "C25804", "0603WAF1002T5E", "B", 0.002, 100, "SMD bottom", ""),
    ("R9 R16", "680", "C23228", "0603WAF6800T5E", "B", 0.0021, 100, "SMD bottom", ""),
    ("R10 R15", "1k", "C21190", "0603WAF1001T5E", "B", 0.0017, 100, "SMD bottom", ""),
    ("R13", "22k", "C31850", "0603WAF2202T5E", "B", 0.0042, 100, "SMD bottom", ""),
    ("J1", "Rain Bird 5-pin", "C54876734", "Female right-angle 1×5 2.54 PM2.54-1x5PWZ-H8.5", "E", 0.15, 5, "hand", "bottom side"),
    ("J2 J3", "Tulip socket 1×9", "C5156450", "Female tulip 1×9 2.54, 3 mm insulator PM254-1-09-Z-3.0-C", "E", 0.3879, 5, "hand", ""),
    ("J4 TP1 TP3", "Male header", "C2337", "Male header 1×40 2.54 (cut: 5 + 5 + 3)", "E", 0.1632, 5, "hand", "one strip per board"),
    ("JP1", "solder jumper", "", "no part (PCB copper)", "", 0.0, 0, "-", "cut to listen"),
]
# on the module (not on the board): 2 round-pin male 1x9 per module, plugged in J2/J3
MODULE_SIDE = ("module", "Round-pin male header 1×9", "C5184054",
               "Male round pins 1×9 2.54, 3 mm spacer MH254V-11-09-1196", "E", 0.3053, 5, "hand",
               "2 per ESP32 module (soldered on the module)")


def main():
    os.makedirs(FAB, exist_ok=True)
    board = pcbnew.LoadBoard(PCB)
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    missing = []
    for refs, value, lcsc, *_ in BOM:
        for r in refs.split():
            fp = fps.get(r)
            if fp is None:
                missing.append(r)
                continue
            fp.SetValue(value)
            if lcsc:
                fp.SetField("LCSC", lcsc)
                fp.GetField("LCSC").SetVisible(False)
    seen = {r for refs, *_ in BOM for r in refs.split()}
    extra = sorted(set(fps) - seen)
    pcbnew.SaveBoard(PCB, board)
    print("missing on the PCB:", missing or "none", "| on the PCB, not in the BOM:", extra or "none")

    # JLCPCB assembly BOM: SMD parts only, one line per LCSC part and side
    with open(os.path.join(FAB, "nomenclature_jlcpcb.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for refs, value, lcsc, part, cls, price, mq, asm, note in BOM:
            if not asm.startswith("SMD"):
                continue
            fpname = fps[refs.split()[0]].GetFPID().GetLibItemName().wx_str()
            w.writerow([value, ",".join(refs.split()), fpname, lcsc])

    for lang in ("en", "fr"):
        total_board, total_order = write_md(lang)
    print("board %.2f $ | minimum order %.2f $" % (total_board, total_order))


FR = {"SMD top": "CMS dessus", "SMD bottom": "CMS dessous", "hand": "main",
      "only 15 in stock": "15 en stock seulement",
      "replaces MB6S: same package, 1000 V, Basic part": "remplace MB6S : même boîtier, 1000 V, pièce Basic",
      "replaces SS110: same package, Basic part": "remplace SS110 : même boîtier, pièce Basic",
      "YNR8040-101M 8×8 mm shielded": "YNR8040-101M 8×8 mm blindée",
      "replaces Sunlord SWPA8040S (not at LCSC): same 8040 footprint":
          "remplace Sunlord SWPA8040S (absente chez LCSC) : même empreinte 8040",
      "Basic part C15849 out of stock": "la Basic C15849 est en rupture",
      "Yageo C14663 out of stock on 19/11/2026": "C14663 Yageo en rupture le 19/11/2026",
      "Rain Bird 5-pin": "Rain Bird 5 broches",
      "Female right-angle 1×5 2.54 PM2.54-1x5PWZ-H8.5": "Femelle coudée 1×5 2,54 PM2.54-1x5PWZ-H8.5",
      "bottom side": "face inférieure", "Tulip socket 1×9": "Support tulipe 1×9",
      "Female tulip 1×9 2.54, 3 mm insulator PM254-1-09-Z-3.0-C": "Femelle tulipe 1×9 2,54, isolant 3 mm PM254-1-09-Z-3.0-C",
      "Male header": "Barrette mâle", "Male header 1×40 2.54 (cut: 5 + 5 + 3)": "Barrette mâle 1×40 2,54 (à couper : 5 + 5 + 3)",
      "one strip per board": "une barrette pour une carte", "solder jumper": "pont de soudure",
      "no part (PCB copper)": "aucun composant (cuivre du PCB)", "cut to listen": "à couper pour écouter",
      "Round-pin male header 1×9": "Barrette mâle tulipe 1×9",
      "Male round pins 1×9 2.54, 3 mm spacer MH254V-11-09-1196": "Mâle broches rondes 1×9 2,54, entretoise 3 mm MH254V-11-09-1196",
      "2 per ESP32 module (soldered on the module)": "2 par module ESP32 (à souder sur le module)",
      "FVH016ADA101M0654 6.3×5.4": "FVH016ADA101M0654 6,3×5,4", "PTC 0.2 A 60 V": "PTC 0,2 A 60 V"}
TXT = {
    "en": dict(file="nomenclature.md", title="# Bill of materials — Rain Bird ESP-ME3 carrier board v2.1",
               note="LCSC references checked on lcsc.com on 19/11/2026 (price in $ excl. tax at the smallest price break).",
               head="| Ref | Value | LCSC | Part | JLC | Qty | Unit $ | Assembly | Note |",
               board="Parts cost for one board: **%.2f $**, of which %.2f $ for the Murata U5.",
               order="LCSC order at minimum quantities (enough for several boards, except U5): **%.2f $**."),
    "fr": dict(file="nomenclature_FR.md", title="# Nomenclature — carte porteuse Rain Bird ESP-ME3 v2.1",
               note="Références LCSC vérifiées sur lcsc.com le 19/11/2026 (prix $ HT au plus petit palier).",
               head="| Repère | Valeur | LCSC | Pièce | JLC | Qté | Prix u. $ | Montage | Remarque |",
               board="Coût des composants pour une carte : **%s $**, dont %s $ pour le Murata U5.",
               order="Commande LCSC aux quantités minimales (de quoi faire plusieurs cartes, sauf U5) : **%s $**."),
}


def write_md(lang):
    t = TXT[lang]
    fr = lang == "fr"
    tr = (lambda x: FR.get(x, x)) if fr else (lambda x: x)
    money = (lambda v, d=2: ("%.*f" % (d, v)).replace(".", ",")) if fr else (lambda v, d=2: "%.*f" % (d, v))
    total_board = total_order = 0.0
    lines = [t["title"], "", t["note"], "", t["head"], "|---|---|---|---|---|---|---|---|---|"]
    for refs, value, lcsc, part, cls, price, mq, asm, note in BOM + [MODULE_SIDE]:
        n = 2 if refs == "module" else (1 if refs.startswith("J4") else len(refs.split()))
        total_board += n * price
        total_order += max(mq, n) * price
        lines.append("| %s | %s | %s | %s | %s | %d | %s | %s | %s |"
                     % (refs, tr(value), lcsc, tr(part), {"B": "Basic", "E": "Extended"}.get(cls, ""), n,
                        money(price, 4), tr(asm), tr(note)))
    if fr:
        lines += ["", t["board"] % (money(total_board), money(7.9302)), t["order"] % money(total_order)]
    else:
        lines += ["", t["board"] % (total_board, 7.9302), t["order"] % total_order]
    open(os.path.join(FAB, t["file"]), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return total_board, total_order

main()

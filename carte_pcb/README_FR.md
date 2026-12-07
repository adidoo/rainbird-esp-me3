# Carte porteuse v2.1 pour le Rain Bird ESP-ME3

*[English version](README.md)*

Carte de 66 × 27 mm, deux couches, qui prend la place du module WiFi LNK2 : elle s'enfiche directement sur le
connecteur 5 broches du programmateur et porte un **ESP32-C6-Zero** Waveshare qui fait tourner le composant ESPHome
de ce dépôt.

> **État : validée.** Fabriquée à partir de ces fichiers, elle fonctionne sur le programmateur (alimentation,
> liaison, Home Assistant).

![Dessus](images/top.png)

| Dessus | Dessous |
|---|---|
| ![3D dessus](images/3d.png) | ![3D dessous](images/3d_bottom.png) |

## Ce que contient la carte

- **Alimentation** par l'alternatif du programmateur : fusible réarmable F1, pont D1 (MB10S), transil D2, abaisseur
  XL7015 (U1, L1, D3) → 5,4 V, Schottky D4 → 5 V pour le module. La masse de la carte est l'alternatif redressé :
  elle **n'est pas** isolée.
- **Liaison** : deux optocoupleurs LTV-357T, comme sur le LNK2 (U2 de la ligne TX du programmateur vers GPIO1,
  U3 de GPIO0 vers la ligne RX du programmateur). UART 9600 8N1, sans inversion : `tx_pin: GPIO0`, `rx_pin: GPIO1`.
- **Écoute passive** (en option) : J4 reçoit un vrai LNK2 ; on coupe le pont JP1, et deux comparateurs LMV331,
  alimentés par un Murata NXE1S0505MC isolé, recopient J_TX / J_RX sur GPIO2 / GPIO3 par deux autres optos, sans
  charger la ligne.
- **Points de test** : TP1 (côté module : GND, 5V, 3V3, TX, RX), J4 (côté programmateur), TP3 (VIN, GND, 5V4).

## Connecteur J1

Barrette femelle coudée 1×5 au pas de 2,54 mm, soudée **sous** la carte ; son entrée dépasse de 7 mm du bord et
s'enfiche directement sur les broches du programmateur.

| Pastille de J1 = broche du programmateur | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Signal | AC (≈ 34,5 V~ / COM) | TX (sortie du programmateur) | COM | RX (entrée du programmateur) | AC (≈ 10 V~ / COM) |

Vu de face, **la broche 1 du programmateur est à gauche**. J4 est reliée fil à fil à J1.

> **Ne pas intervertir J1 et J4 au soudage.** J1 (femelle coudée) va dans les 5 trous à côté de R2, au bord du haut ;
> J4 (mâle) dans la bande du bas marquée « LNK2 ». Intervertie, la carte s'enfiche par le mauvais bord, tournée de
> 180° : l'alimentation fonctionne mais TX et RX sont croisés et le programmateur ne répond pas.

## Commande chez JLCPCB

Tout est dans `fab/` :

| Fichier | Usage |
|---|---|
| `gerber_jlcpcb_v21.zip` | Gerber + perçages, à déposer tel quel |
| `nomenclature_jlcpcb.csv` | Nomenclature (références LCSC) |
| `cpl_jlcpcb.csv` | Placement, rotations déjà corrigées pour JLCPCB |
| `nomenclature_FR.md` | Liste lisible avec les prix (`nomenclature.md` en anglais) |
| `gerber/`, `pos_kicad.csv` | Gerber décompressés, placement brut de KiCad |

PCB : 2 couches, FR-4 1,6 mm, cuivre 1 oz, pistes 0,3 mm, isolement 0,2 mm, vias 0,8/0,4 mm. **Assemblage : face
dessus seulement** (24 composants). Vérifier dans l'aperçu de placement de JLCPCB la polarité de D1 et le sens de
U1/U5.

À souder ensuite à la main : les 13 composants 0603 du dessous, J1, les deux supports tulipe 1×9 J2/J3 du module (et
des barrettes à broches rondes sur le module), J4, TP1, TP3.

## Avant la première mise sous tension

1. **Sens du module : USB-C vers le centre de la carte** (la rangée 5V·GND·3V3·GPIO0-5 va dans J2).
2. Carte enfichée, module retiré : J4-1 ↔ J4-3 ≈ 34,5 V~, J4-5 ↔ J4-3 ≈ 10 V~ (l'inverse signale J1 et J4 interverties) ; puis TP3 : VIN ≈ 38 V, 5V4 ≈ 5,4 V.
3. Ne jamais brancher l'USB du module quand la carte est alimentée par le programmateur (masse non isolée), ni relier
   un oscilloscope ou un PC relié à la terre à la masse de la carte.

## Régénérer

La carte est produite par un script, il n'y a pas de schéma. Avec le Python de KiCad 10, depuis `kicad/` :

```
"%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" gen_carte.py --route   # placement, routage (Freerouting 1.9.0, FREEROUTING=chemin du .jar)
"%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" nomenclature.py        # nomenclature
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o ../fab/gerber/ rainbird_me3_carte.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-units mm --excellon-separate-th -o ../fab/gerber/ rainbird_me3_carte.kicad_pcb
kicad-cli pcb export pos --format csv --units mm --side both -o ../fab/pos_kicad.csv rainbird_me3_carte.kicad_pcb
"%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" fab_jlcpcb.py          # placement JLCPCB + zip
```

`drc.rpt` : aucun élément non connecté, aucune erreur d'isolement ni de bord. Les écarts restants sont voulus
(écoute logée sous le module, sérigraphie).

## Licence

MIT, voir `../LICENSE`.

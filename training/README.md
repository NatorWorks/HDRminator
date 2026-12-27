# Training der KI

Zwei Netze stecken in HDRminator:

- **DynaNet** (`dyna.pt`): Himmel, Milchstraßenband, Belichtungskarte und Szene. Grundlage: MobileNetV2 von d-li14 (Apache 2.0).
- **RauschNet** (`rausch.pt`): Entrauschen. Von Grund auf trainiert.

Ablauf: `prep.py` und `prep2.py` (Bilder sammeln), `teach.py` (Himmelsmasken), `train_net.py`, danach `train_net2.py` (Feinschliff), `train_dn.py` (Entrauschen), `export.py` (Umwandlung für ncnn). `eval.py` und `ev_dn.py` messen die Güte an Bildern, die nicht im Training waren.

Die Trainingsfotos sind nicht enthalten. `bilderliste.txt` nennt die Dateinamen. Quellen: Hintergrundbild-Pakete von Ubuntu, `elementary/wallpapers`, `pop-os/wallpapers` und `djob/data-stunning` auf GitHub. Lizenzen der Fotos: vor allem CC0, CC BY und CC BY-SA, einige GPL. Das Milchstraßenpanorama von Axel Mellinger stammt aus dem Paket `stellarium-data`.

Die Skripte sind Arbeitsskripte und erwarten die Ordner aus dem ursprünglichen Arbeitsverzeichnis.

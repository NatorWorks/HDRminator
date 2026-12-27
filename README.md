<p align="center"><img src="icon256.png" width="128" alt="HDRminator"></p>

# HDRminator

**HDR-Fotobearbeitung für Linux und Windows mit KI, die nur auf deinem Computer läuft.** Ein Projekt von Sascha Pape.

![HDRminator: Hauptfenster mit Vorher und Nachher](bilder/01-hauptfenster.png)

## Was es kann

- 2 bis 9 Belichtungen zu einem HDR-Bild verrechnen, mit Ausrichtung und Geisterbild-Entfernung
- KI-Tonemapping, Himmelserkennung und KI-Entrauschen, ganz ohne Internet
- Milchstraßenmodus, der Himmel, Milchstraßenband und Landschaft getrennt behandelt
- 47 Looks und 69 LUTs, eigene `.cube`-Dateien hinzufügbar
- Vorher/Nachher mit Schieberegler, alle Regler jederzeit änderbar
- Import: RAW, DNG, JPEG, TIFF, PNG. Export: JPEG, PNG, TIFF, DNG
- Stapelverarbeitung, Oberfläche auf Deutsch und Englisch, X11 und Wayland

## Bilder

**Milchstraßenmodus:** Die KI erkennt das Band und behandelt Himmel und Landschaft getrennt.

![Milchstraßenmodus](bilder/02-milchstrassenmodus.png)

**Himmel und Vordergrund** lassen sich einzeln regeln.

![Sonnenuntergang](bilder/03-sonnenuntergang.png)

**Dramatischer HDR-Look**

![Dramatischer HDR-Look](bilder/04-dramatischer-hdr-look.png)

**LUTs und Gradationskurve**

![LUTs und Gradationskurve](bilder/05-luts-und-gradationskurve.png)

**Belichtungsreihe zu HDR verrechnen**

![Belichtungsreihe](bilder/06-belichtungsreihe.png)

## Installieren

Die Pakete liegen unter **Releases**. Es wird nichts aus dem Internet nachgeladen.

**Windows 10 und 11 (64 Bit)**: `HDRminator-1.0.1-Setup.exe` herunterladen und starten. Meldet sich Windows mit „Der Computer wurde durch Windows geschützt“, auf „Weitere Informationen“ und dann „Trotzdem ausführen“ klicken. Das Setup ist nicht signiert.

**Linux Mint, Ubuntu, Debian**

```
sudo apt install ./hdrminator_1.0.1_amd64.deb
```

**Fedora**

```
sudo dnf install ./hdrminator-1.0.1-1.x86_64.rpm
```

Voraussetzungen: 64 Bit, ab Ubuntu 22.04, Mint 21, Debian 12 oder einem aktuellen Fedora, dazu eine Grafikkarte mit OpenGL 3.3. Die KI nutzt Vulkan, sonst den Prozessor.

## Bekannte Grenzen

- Manche ganz neuen Kameras und Nikon „High Efficiency“ (HE/HE*) werden noch nicht gelesen.
- Nächtliche Stadtfotos ordnet die KI oft falsch ein. Dann den Look von Hand wählen.

## Aus dem Quelltext

```
./umgebung.sh        # lädt Python und Bibliotheken in diesen Ordner
./start.sh           # startet HDRminator
./paket-bauen.sh     # baut .deb und .rpm in den Ordner out
windows/bauen.sh     # baut das Windows-Setup, ebenfalls unter Linux
```

Zum Bauen der Pakete werden `patchelf`, `dpkg-deb`, `rpmbuild`, `strip` und ImageMagick gebraucht.

## Unterstützen

Dir gefällt HDRminator? [Spendiere einen Kaffee über PayPal](https://www.paypal.com/donate/?business=sascha.pape%40gmx.net&no_recurring=0&item_name=HDRminator&currency_code=EUR).

## Lizenz

© 2026 Sascha Pape. Freie Software unter der [GNU GPL Version 3](LICENSE), ohne jede Gewährleistung. Bibliotheken und LUTs haben eigene Lizenzen, siehe [LIZENZEN.md](LIZENZEN.md).

---

**English:** HDRminator is an HDR photo editor for Linux and Windows with AI that runs entirely on your computer. It merges brackets, develops RAW files and has a dedicated Milky Way mode. Get the packages from **Releases**. The interface is available in German and English. Licensed under the GNU GPL version 3.

**Fotos in den Bildschirmfotos / photos in the screenshots:** Tal: Brodie Vissers (CC0) · Milchstraße: Jeff Morgan ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), bearbeitet / edited) · Boote: Quangpraha (CC0) · Berggrat: Rosan Harmens (CC0) · Hochhaus: jplenio (CC0)

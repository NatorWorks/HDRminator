# Lizenzen und Quellen

**HDRminator** © 2026 Sascha Pape

HDRminator ist freie Software. Du darfst das Programm unter den Bedingungen der **GNU General Public License Version 3** (nur Version 3) benutzen, weitergeben und verändern. Es wird ohne jede Gewährleistung bereitgestellt. Der vollständige Text liegt in `GPL-3.txt`.

Alle Lizenztexte liegen im Ordner `/opt/hdrminator/lizenzen` (im Quelltext: `lizenzen`).

## Mitgelieferte LUTs

| Dateien | Quelle | Lizenz |
|---|---|---|
| Anime, BleachBypass1–4, CandleLight, CrispWarm, CrispWinter, DropBlues, EdgyEmber, FallColors, FoggyNight, FuturisticBleak1–4, LateSunset, Moonlight, NightFromDay, RedBlueYellow, Smokey, SoftWarming, TealMagentaGold, TealOrange, TealOrange1–3, TensionGreen1–4 | RawTherapee Film Simulation Collection (Pat David, Pavlov Dmitry, Michael Ezra) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.de) |
| AnalogFX, GoldFX, TechnicalFX, ZilverFX | PictureFX CLUTs, Marc Roovers (digicrea.be) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.de) |
| slay-01 bis slay-05 | slaycamera/luts, slay | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de) |
| Street Monochrome | Ivan Bogachev | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de) |
| Bleach Bypass, Cool Night, Cross Process, Faded Matte, Golden Hour, Mono Noir, Soft Pastel, Teal Orange, Vivid Pop, Warm Film | Cray5TP/lut-looks | MIT |

Geändert wurde nur das Dateiformat (Umrechnung nach .cube, teils mit weniger Stützstellen). Die LUTs behalten ihre eigene Lizenz und fallen nicht unter die GPL.

## KI

Beide Netze wurden für HDRminator trainiert. Grundlage des Szenennetzes ist MobileNetV2 (d-li14, Apache 2.0). Als Trainingsfotos dienten frei lizenzierte Hintergrundbilder aus Ubuntu, elementary OS und Pop!_OS sowie Landschaftsfotos von Wikimedia Commons. Die Himmelsmasken entstanden mit Hilfe von Sky-Segmentation-and-Post-processing (xiongzhu666, MIT). Für künstlich erzeugte Übungsbilder diente das Milchstraßenpanorama von Axel Mellinger, wie es in Stellarium enthalten ist. Die Fotos selbst sind nicht Teil des Programms.

## Programmbibliotheken

Die Bibliotheken sind unverändert übernommen; nicht benötigte Teile und Debug-Symbole wurden weggelassen. Sie liegen als einzelne Dateien vor und lassen sich austauschen. Über die Links bekommst du den passenden Quelltext.

| Bibliothek | Version | Lizenz | Quelltext |
|---|---|---|---|
| Qt 6 | 6.12.1 | LGPL 3 | [download.qt.io](https://download.qt.io/official_releases/qt/6.12/6.12.1/) |
| PySide6, Shiboken6 | 6.12.1 | LGPL 3 | [download.qt.io](https://download.qt.io/official_releases/QtForPython/pyside6/) |
| LibRaw | 0.22.2 | LGPL 2.1 | [github.com/LibRaw](https://github.com/LibRaw/LibRaw) |
| rawpy | 0.28.0 | MIT | [github.com/letmaik/rawpy](https://github.com/letmaik/rawpy) |
| OpenCV | 5.1.0 | Apache 2.0 | [github.com/opencv](https://github.com/opencv/opencv-python) |
| FFmpeg (Teil von OpenCV) | aus opencv-python 5.1.0.95 | LGPL 2.1 oder neuer | [ffmpeg.org](https://ffmpeg.org/download.html) |
| ncnn | 1.0.20261020 | BSD 3-Clause | [github.com/Tencent/ncnn](https://github.com/Tencent/ncnn) |
| NumPy | 2.5.5 | BSD 3-Clause | [github.com/numpy](https://github.com/numpy/numpy) |
| Pillow | 13.0.0 | MIT-CMU | [github.com/python-pillow](https://github.com/python-pillow/Pillow) |
| tifffile, ExifRead | 2026.12.12, 3.5.1 | BSD 3-Clause | [pypi.org](https://pypi.org/project/tifffile/) |
| moderngl, glcontext | 5.13.0, 3.3.0 | MIT | [github.com/moderngl](https://github.com/moderngl/moderngl) |
| Python | 3.12.16 | PSF | [python.org](https://www.python.org/downloads/source/) |
| GCC-Laufzeit (libgcc, libgomp, libquadmath) | | GPL 3 mit GCC Runtime Library Exception | [gcc.gnu.org](https://gcc.gnu.org/) |
| xcb-util, libxkbcommon, bzip2, expat, libffi, xz, zlib, zstd | | MIT- und BSD-artig | [conda-forge.org](https://conda-forge.org/) |

Hinweise zu weiterem Fremdcode in Qt stehen in der [Qt-Dokumentation](https://doc.qt.io/qt-6/licenses-used-in-qt.html). OpenCV und Pillow enthalten weitere Bibliotheken; ihre Lizenztexte stehen in den Dateien `opencv_python_headless-LICENSE-3RD-PARTY.txt` und `pillow-LICENSE.txt`.

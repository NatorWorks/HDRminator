#!/bin/bash
set -e
W=${W:-$(cd "$(dirname "$0")" && pwd)}; V=1.0.1; R=$W/root; rm -rf $R; O=$R/opt/hdrminator; mkdir -p $O $R/usr/{bin,share/{applications,metainfo,icons/hicolor/scalable/apps,icons/hicolor/256x256/apps,mime/packages,doc/hdrminator}}
cp -a $W/rt $O/python; P=$O/python; S=$P/lib/python3.12/site-packages
cd $P; rm -rf conda-meta include share man ssl compiler_compat etc lib/{cmake,pkgconfig,terminfo,tcl*,tk*,itcl*,thread*,Tk*,tdbc*,sqlite3*} lib/*.a lib/python3.12/{test,idlelib,tkinter,turtledemo,ensurepip,lib2to3,pydoc_data,config-*} lib/lib{tcl,tk,ssl,crypto,sqlite3,ncurses,tinfo,readline,form,menu,panel,asan,tsan,lsan,ubsan,itm,hwasan,python3.so}* x86_64-conda* 
rm -f lib/python3.12/lib-dynload/{_ssl,_hashlib,_sqlite3,_tkinter,readline,_curses*,_test*,xx*,nis,_crypt}*.so; rm -f lib/lib{history,nsl,crypt}.*;     # GPL-Reste und Unbenutztes
 mkdir b2; cp -a bin/python3.12 b2/; rm -rf bin; mv b2 bin; ln -s python3.12 bin/python3
cd $S; rm -rf pip* setuptools* wheel* bin */tests */test numpy/_core/tests numpy/f2py numpy/_core/include cv2/data cv2/gapi cv2/typing cv2/mat_wrapper/../utils/__pycache__ pnnx* ncnn/model_zoo ncnn/utils
Q=$S/PySide6; cd $Q; rm -rf Qt/{qml,libexec,metatypes,resources} doc typesystems glue include scripts support lib*.a designer linguist lrelease lupdate assistant qml* rcc uic balsam* svgtoqml *.pyi
for f in Qt*.abi3.so; do case $f in QtCore.*|QtGui.*|QtWidgets.*|QtSvg.*|QtDBus.*) ;; *) rm -f $f;; esac; done; rm -f libpyside6qml*
cd Qt/lib; for f in *; do case $f in libQt6Core.*|libQt6Gui.*|libQt6Widgets.*|libQt6Svg.*|libQt6DBus.*|libQt6XcbQpa.*|libQt6Wayland*|libQt6WlShell*|libQt6OpenGL.*|libQt6EglF*|libicu*) ;; *) rm -rf $f;; esac; done
rm -f libQt6Wayland*Compositor*; cd ../plugins; for f in *; do case $f in platforms|platformthemes|platforminputcontexts|imageformats|iconengines|xcbglintegrations|wayland*) ;; *) rm -rf $f;; esac; done; rm -rf wayland-graphics-integration-server platforminputcontexts/libqtvirtual*; cd platforms; for f in *; do case $f in libqxcb*|libqwayland*|libqoffscreen*) ;; *) rm -f $f;; esac; done
cd ../imageformats; ls | grep -vE 'svg|jpeg|ico' | xargs rm -f; cd $Q/Qt/translations; ls | grep -v qtbase_de | xargs rm -f
find $R -name __pycache__ -prune -exec rm -rf {} +; find $R -name '*.pyi' -delete
mkdir -p $O/xcb; for l in xcb-cursor.so.0 xcb-icccm.so.4 xcb-image.so.0 xcb-keysyms.so.1 xcb-render-util.so.0 xcb-util.so.1 xkbcommon-x11.so.0 xkbcommon.so.0; do cp -L $W/xcb/lib/lib$l $O/xcb/; done; patchelf --remove-rpath $O/xcb/*
cp -a $W/app $O/app; cp -a $W/lizenzen $O/lizenzen; find $O/app -name __pycache__ -prune -exec rm -rf {} +
find $O -type f \( -name '*.so*' -o -name python3.12 \) -exec strip --strip-unneeded {} + 2>/dev/null || true
$P/bin/python3 -I -m compileall -q -j2 --invalidation-mode unchecked-hash $P/lib $O/app -s $R || true
cat > $R/usr/bin/hdrminator <<'X'
#!/bin/sh
D=/opt/hdrminator
# Fehlt eine kleine X11-Bibliothek im System, wird die mitgelieferte benutzt
L=$( (/sbin/ldconfig -p || ldconfig -p) 2>/dev/null)
T="${XDG_CACHE_HOME:-$HOME/.cache}/hdrminator/lib"
X=""
for f in "$D"/xcb/*.so*; do case "$L" in *"${f##*/}"*) ;; *) mkdir -p -m 700 "$T"; ln -sfn "$f" "$T/${f##*/}"; X="$T";; esac; done
[ -n "$X" ] && export LD_LIBRARY_PATH="$X${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
unset PYTHONHOME PYTHONSTARTUP
export PYTHONPATH="$D/app" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
exec "$D/python/bin/python3" -s -m hdrminator "$@"
X
chmod 755 $R/usr/bin/hdrminator
cat > $R/usr/share/applications/hdrminator.desktop <<'X'
[Desktop Entry]
Type=Application
Name=HDRminator
GenericName=HDR Photo Editor
GenericName[de]=HDR-Fotobearbeitung
Comment=Create HDR photos with local AI
Comment[de]=HDR-Fotos mit lokaler KI erstellen und bearbeiten
Exec=hdrminator %F
Icon=hdrminator
Terminal=false
Categories=Graphics;Photography;2DGraphics;RasterGraphics;
Keywords=HDR;RAW;Photo;Foto;Milky Way;Milchstraße;LUT;Tonemapping;
MimeType=image/jpeg;image/png;image/tiff;image/x-adobe-dng;image/x-canon-cr2;image/x-canon-cr3;image/x-nikon-nef;image/x-sony-arw;image/x-fuji-raf;image/x-olympus-orf;image/x-panasonic-rw2;image/x-pentax-pef;application/x-hdrminator;
StartupWMClass=hdrminator
StartupNotify=true
X
cp $W/app/hdrminator/data/hdrminator.svg $R/usr/share/icons/hicolor/scalable/apps/; convert -background none $W/app/hdrminator/data/hdrminator.svg -resize 256x256 $W/i256.png; cp $W/icon256.png $R/usr/share/icons/hicolor/256x256/apps/hdrminator.png 2>/dev/null || cp $W/i256.png $R/usr/share/icons/hicolor/256x256/apps/hdrminator.png
cat > $R/usr/share/mime/packages/hdrminator.xml <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info"><mime-type type="application/x-hdrminator"><comment>HDRminator project</comment><comment xml:lang="de">HDRminator-Projekt</comment><sub-class-of type="application/json"/><glob pattern="*.hdrm"/><glob pattern="*.dyna"/></mime-type></mime-info>
X
cat > $R/usr/share/metainfo/io.github.saschapape.hdrminator.metainfo.xml <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<component type="desktop-application">
  <id>io.github.saschapape.hdrminator</id>
  <metadata_license>CC0-1.0</metadata_license>
  <project_license>GPL-3.0-only</project_license>
  <name>HDRminator</name>
  <summary>Create and edit HDR photos with local AI</summary>
  <summary xml:lang="de">HDR-Fotos mit lokaler KI erstellen und bearbeiten</summary>
  <developer id="io.github.saschapape"><name>Sascha Pape</name></developer>
  <description>
    <p>HDRminator merges bracketed exposures and develops single photos and RAW files into natural or dramatic HDR images. All AI runs on your computer.</p>
    <p xml:lang="de">HDRminator verrechnet Belichtungsreihen und entwickelt einzelne Fotos und RAW-Dateien zu natürlichen oder dramatischen HDR-Bildern. Die KI läuft vollständig auf deinem Computer.</p>
    <ul><li>AI tone mapping and sky detection</li><li xml:lang="de">KI-Tonemapping und Himmelserkennung</li><li>Milky Way mode for nightscapes</li><li xml:lang="de">Milchstraßenmodus für Nachtlandschaften</li><li>Looks and .cube LUTs</li><li xml:lang="de">Looks und .cube-LUTs</li></ul>
  </description>
  <launchable type="desktop-id">hdrminator.desktop</launchable>
  <icon type="stock">hdrminator</icon>
  <provides><binary>hdrminator</binary></provides>
  <categories><category>Graphics</category><category>Photography</category></categories>
  <content_rating type="oars-1.1"/>
  <releases><release version="1.0.1" date="2026-12-27"/><release version="1.0" date="2026-12-27"><description><p>First public release</p><p xml:lang="de">Erste öffentliche Version</p></description></release></releases>
</component>
X
cp $W/AENDERUNGEN.txt $W/app/hdrminator/data/LIZENZEN.md $R/usr/share/doc/hdrminator/; cp $W/copyright $R/usr/share/doc/hdrminator/copyright
find $R -type d -exec chmod 755 {} +; du -sh $O
[ "$1" = nur-baum ] && exit 0
mkdir -p $W/out; cd $W
# ---- deb ----
rm -rf deb_root; cp -a $R deb_root; mkdir -p deb_root/DEBIAN; cat > deb_root/DEBIAN/control <<X
Package: hdrminator
Version: $V
Section: graphics
Priority: optional
Architecture: amd64
Maintainer: Sascha Pape <noreply@localhost>
Installed-Size: $(du -sk $R | cut -f1)
Conflicts: dynaminator
Replaces: dynaminator
Provides: dynaminator
Depends: libc6 (>= 2.34), libegl1, libgl1
Recommends: libegl-mesa0, libgl1-mesa-dri, libvulkan1, mesa-vulkan-drivers
Description: HDR-Fotobearbeitung mit lokaler KI
 HDRminator verrechnet Belichtungsreihen zu HDR-Bildern und entwickelt
 einzelne Fotos und RAW-Dateien. Mit KI-Tonemapping, Milchstrassenmodus,
 Looks und .cube-LUTs. Alle Bilder bleiben auf dem Computer.
X
cat > deb_root/DEBIAN/postinst <<'X'
#!/bin/sh
set -e
command -v update-desktop-database >/dev/null && update-desktop-database -q || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -f /usr/share/icons/hicolor || true
command -v update-mime-database >/dev/null && update-mime-database /usr/share/mime || true
exit 0
X
cat > deb_root/DEBIAN/postrm <<'X'
#!/bin/sh
set -e
if [ "$1" = remove ] || [ "$1" = purge ]; then rm -rf /opt/hdrminator; fi
command -v update-desktop-database >/dev/null && update-desktop-database -q || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -f /usr/share/icons/hicolor || true
command -v update-mime-database >/dev/null && update-mime-database /usr/share/mime || true
exit 0
X
sed -i "1r $W/schreibtisch.sh" deb_root/DEBIAN/postinst deb_root/DEBIAN/postrm  # Symbol auf dem Schreibtisch
chmod 755 deb_root/DEBIAN/post*; (cd deb_root && find usr opt -type f -print0 | xargs -0 md5sum > DEBIAN/md5sums)
dpkg-deb --root-owner-group -Zxz -z6 --build deb_root out/hdrminator_${V}_amd64.deb
# ---- rpm ----
rm -rf rpmb; mkdir -p rpmb/{BUILD,RPMS,SPECS,SOURCES}; cat > rpmb/SPECS/d.spec <<X
Name: hdrminator
Version: $V
Release: 1
Summary: HDR-Fotobearbeitung mit lokaler KI
License: GPL-3.0-only AND LGPL-3.0-only AND LGPL-2.1-or-later AND Apache-2.0 AND BSD-3-Clause AND MIT AND PSF-2.0 AND CC-BY-SA-4.0 AND CC-BY-4.0
Group: Applications/Multimedia
AutoReqProv: no
Obsoletes: dynaminator < 1.0.2
Provides: dynaminator = 1.0.2
Requires: glibc >= 2.34, libglvnd-egl, libglvnd-glx, mesa-libEGL, mesa-dri-drivers
Recommends: vulkan-loader, mesa-vulkan-drivers
%global __os_install_post %{nil}
%global debug_package %{nil}
%global _build_id_links none
%define _binary_payload w6.xzdio
%description
HDRminator verrechnet Belichtungsreihen zu HDR-Bildern und entwickelt einzelne Fotos und RAW-Dateien. Mit KI-Tonemapping, Milchstraßenmodus, Looks und .cube-LUTs. Alle Bilder bleiben auf dem Computer.
%install
mkdir -p %{buildroot}; cp -a $R/. %{buildroot}/
%files
%defattr(-,root,root,-)
/opt/hdrminator
/usr/bin/hdrminator
/usr/share/applications/hdrminator.desktop
/usr/share/metainfo/io.github.saschapape.hdrminator.metainfo.xml
/usr/share/icons/hicolor/scalable/apps/hdrminator.svg
/usr/share/icons/hicolor/256x256/apps/hdrminator.png
/usr/share/mime/packages/hdrminator.xml
%doc /usr/share/doc/hdrminator
%post
update-desktop-database -q /usr/share/applications >/dev/null 2>&1 || :
gtk-update-icon-cache -q -f /usr/share/icons/hicolor >/dev/null 2>&1 || :
update-mime-database /usr/share/mime >/dev/null 2>&1 || :
%postun
update-desktop-database -q /usr/share/applications >/dev/null 2>&1 || :
gtk-update-icon-cache -q -f /usr/share/icons/hicolor >/dev/null 2>&1 || :
update-mime-database /usr/share/mime >/dev/null 2>&1 || :
X
sed -i -e "/^%post$/r $W/schreibtisch.sh" -e "/^%postun$/r $W/schreibtisch.sh" rpmb/SPECS/d.spec
rpmbuild -bb --quiet --define "_topdir $W/rpmb" --target x86_64 rpmb/SPECS/d.spec; cp rpmb/RPMS/x86_64/*.rpm out/; ls -la out

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import os
from PySide6.QtCore import Qt,QSize
from PySide6.QtGui import QPixmap,QIcon
from PySide6.QtWidgets import *
from .. import VERSION,APP
from ..engine import io,merge,presets as PS
from . import icons
from .widgets import T,Slide
def btns(d,ok):
    b=QDialogButtonBox(QDialogButtonBox.Cancel); b.button(QDialogButtonBox.Cancel).setText(T('Abbrechen','Cancel')); o=b.addButton(ok,QDialogButtonBox.AcceptRole); o.setDefault(True); b.accepted.connect(d.accept); b.rejected.connect(d.reject); return b,o
FM=[('jpg','JPEG','.jpg'),('png8','PNG 8 Bit','.png'),('png16','PNG 16 Bit','.png'),('tif8','TIFF 8 Bit','.tif'),('tif16','TIFF 16 Bit','.tif'),('dng','DNG linear 16 Bit','.dng')]
class Files(QListWidget):
    def __init__(s): super().__init__(); s.setObjectName('files'); s.setSelectionMode(QAbstractItemView.ExtendedSelection); s.setAcceptDrops(True); s.cb=None
    def dragEnterEvent(s,e): e.mimeData().hasUrls() and e.acceptProposedAction()
    dragMoveEvent=dragEnterEvent
    def dropEvent(s,e): s.add([u.toLocalFile() for u in e.mimeData().urls()])
    def all(s): return [s.item(i).data(Qt.UserRole) for i in range(s.count())]
    def add(s,fs):
        h=set(s.all())
        for f in fs:
            if os.path.isfile(f) and os.path.splitext(f)[1].lower() in io.ALL and f not in h:
                h.add(f); m=io.read_meta(f); t=os.path.basename(f)
                if m.get('exp'): x=m['exp']; t+='     '+(f'1/{round(1/x)} s' if x<.4 else f'{x:g} s')+(f'  f/{m["f"]:g}' if m.get('f') else '')+(f'  ISO {m["iso"]:g}' if m.get('iso') else '')
                i=QListWidgetItem(t); i.setData(Qt.UserRole,f); i.setToolTip(f); s.addItem(i)
        s.cb and s.cb()
    def rem(s): [s.takeItem(s.row(i)) for i in s.selectedItems()]; s.cb and s.cb()
def filebar(d,l,dir_,filt):
    r=QHBoxLayout(); a=QPushButton(icons.icon('plus'),T('Bilder hinzufügen…','Add images…')); a.clicked.connect(lambda:l.add(QFileDialog.getOpenFileNames(d,T('Bilder wählen','Choose images'),dir_,filt)[0])); b=QPushButton(icons.icon('trash'),T('Entfernen','Remove')); b.clicked.connect(l.rem); r.addWidget(a); r.addWidget(b); r.addStretch(1); return r
class MergeDialog(QDialog):
    def __init__(s,p,files,dir_,filt):
        super().__init__(p); s.setWindowTitle(T('Belichtungsreihe zu HDR','Merge bracket to HDR')); s.resize(600,480); v=QVBoxLayout(s); q=QLabel(T('2 bis 9 Aufnahmen desselben Motivs mit verschiedener Belichtung. RAW-Dateien ergeben das beste Ergebnis.','2 to 9 shots of the same scene with different exposure. RAW files give the best result.')); q.setWordWrap(True); v.addWidget(q); s.l=Files(); v.addLayout(filebar(s,s.l,dir_,filt)); v.addWidget(s.l,1)
        s.al=QCheckBox(T('Bilder automatisch ausrichten (bei Aufnahmen aus der Hand)','Align images automatically (for handheld shots)')); s.al.setChecked(True); v.addWidget(s.al); r=QHBoxLayout(); s.gh=QCheckBox(T('Geisterbilder entfernen','Remove ghosts')); s.gh.setChecked(True); s.gh.setToolTip(T('Bewegte Dinge wie Menschen, Wellen oder Äste werden nur aus einem Bild übernommen.','Moving things such as people, waves or branches are taken from one image only.')); s.dg=Slide(10); s.dg.setRange(10,100); s.dg.setValue(60); s.dg.setAccessibleName(T('Stärke','Strength')); s.gh.toggled.connect(s.dg.setEnabled); r.addWidget(s.gh); r.addWidget(s.dg,1); v.addLayout(r); b,s.ok=btns(s,T('HDR berechnen','Merge HDR')); v.addWidget(b); s.l.cb=s.chk; s.l.add(files); s.chk()
    def chk(s): s.ok.setEnabled(2<=s.l.count()<=9)
    def files(s): return s.l.all()
def fmtrow(cfg):
    f=QComboBox(); [f.addItem(n,k) for k,n,_ in FM]; e=cfg or {}; f.setCurrentIndex(max(0,f.findData(e.get('fmt')))); q=QSpinBox(); q.setRange(50,100); q.setValue(e.get('q',95)); q.setSuffix(' %'); g=lambda *_:q.setEnabled(f.currentData()=='jpg'); f.currentIndexChanged.connect(g); g(); return f,q
class ExportDialog(QDialog):
    def __init__(s,p,size,name,dir_,cfg):
        super().__init__(p); s.setWindowTitle(T('Exportieren','Export')); s.size_=size; s.dir=dir_; s.name=name; e=cfg.get('export') or {}; f=QFormLayout(s); f.setSpacing(12); f.setContentsMargins(18,18,18,14); s.f,s.q=fmtrow(e); f.addRow(T('Format','Format'),s.f); f.addRow(T('JPEG-Qualität','JPEG quality'),s.q); s.z=QComboBox(); m=max(size); s.z.addItem(T(f'Original ({size[0]} × {size[1]})',f'Original ({size[0]} × {size[1]})'),0)
        for n in(7680,5120,3840,2560,1920,1200):
            if n<m: s.z.addItem(T(f'Lange Seite {n} Pixel',f'Long side {n} pixels'),n)
        i=s.z.findData(e.get('size',0)); s.z.setCurrentIndex(max(0,i)); f.addRow(T('Größe','Size'),s.z); s.h=QLabel(); s.h.setObjectName('dim'); s.h.setWordWrap(True); s.h.setMinimumWidth(400); s.h.setMinimumHeight(38); f.addRow(s.h); s.f.currentIndexChanged.connect(s.hint); s.hint(); b,_=btns(s,T('Speichern unter…','Save as…')); f.addRow(b)
    def hint(s,*_): s.h.setText({'jpg':T('Für Internet, Druckdienste und zum Teilen.','For web, print services and sharing.'),'png8':T('Verlustfrei, für das Internet.','Lossless, for the web.'),'png16':T('Verlustfrei mit feinsten Abstufungen.','Lossless with the finest gradation.'),'tif8':T('Verlustfrei, für ältere Programme.','Lossless, for older programs.'),'tif16':T('Beste Wahl für die Weiterbearbeitung in GIMP, Photoshop oder darktable.','Best choice for further editing in GIMP, Photoshop or darktable.'),'dng':T('Das fertige Bild als lineares DNG, zum Öffnen in RAW-Programmen.','The finished image as linear DNG, to open in RAW software.')}[s.f.currentData()])
    def accept(s):
        k=s.f.currentData(); x=next(e for a,_,e in FM if a==k); b=os.path.splitext(os.path.basename(s.name))[0]+'_HDRminator'+x; p,_=QFileDialog.getSaveFileName(s,T('Speichern unter','Save as'),os.path.join(s.dir,b),f'{s.f.currentText()} (*{x})')
        if not p: return
        if os.path.splitext(p)[1].lower() not in({'.jpg','.jpeg'} if k=='jpg' else {'.tif','.tiff'} if x=='.tif' else {x}): p+=x
        if os.path.exists(s.name) and os.path.realpath(p)==os.path.realpath(s.name): QMessageBox.warning(s,APP,T('Das Original wird nicht überschrieben. Bitte einen anderen Namen wählen.','The original will not be overwritten. Please choose another name.')); return
        s.p=p; super().accept()
    def result_(s): n=s.z.currentData(); return dict(path=s.p,fmt=s.f.currentData(),q=s.q.value(),size=n,scale=n/max(s.size_) if n else 1.)
class BatchDialog(QDialog):
    def __init__(s,p,dir_,filt,has):
        super().__init__(p); s.setWindowTitle(T('Stapelverarbeitung','Batch processing')); s.resize(660,560); v=QVBoxLayout(s); s.l=Files(); v.addLayout(filebar(s,s.l,dir_,filt)); v.addWidget(s.l,1); s.c=QCheckBox(T('Belichtungsreihen automatisch erkennen und zu HDR verrechnen','Detect brackets automatically and merge to HDR')); s.c.setChecked(True); v.addWidget(s.c); s.info=QLabel(''); s.info.setObjectName('dim'); v.addWidget(s.info); s.c.toggled.connect(lambda *_:s.chk()); f=QFormLayout(); v.addLayout(f); s.k=QComboBox(); s.k.addItem(T('KI-Automatik für jedes Bild','AI auto for every image'),'auto')
        if has: s.k.addItem(T('Aktuelle Regler','Current sliders'),'cur')
        for n,w,_ in PS.user_presets(): s.k.addItem('★ '+n,w)
        for b in PS.B: s.k.addItem(T(b[1],b[2]),PS.merge_preset(None,b[3]))
        f.addRow(T('Look','Look'),s.k); s.f,s.q=fmtrow(p.cfg.get('export')); r=QHBoxLayout(); r.addWidget(s.f,1); r.addWidget(s.q); f.addRow(T('Format','Format'),r); r=QHBoxLayout(); s.o=QLineEdit(os.path.join(dir_,'HDRminator')); b=QPushButton(T('Wählen…','Choose…')); b.clicked.connect(lambda:(lambda d:d and s.o.setText(d))(QFileDialog.getExistingDirectory(s,T('Zielordner','Target folder'),dir_))); r.addWidget(s.o,1); r.addWidget(b); f.addRow(T('Zielordner','Target folder'),r); b,s.ok=btns(s,T('Starten','Start')); v.addWidget(b); s.l.cb=s.chk; s.chk()
    def chk(s):
        a=s.l.all(); s.g=merge.groups(a) if s.c.isChecked() and a else [[x] for x in a]; m=sum(len(g)>1 for g in s.g); s.info.setText(T(f'{len(a)} Dateien, daraus werden {len(s.g)} Bilder ({m} HDR-Reihen)',f'{len(a)} files become {len(s.g)} images ({m} HDR brackets)') if a else T('Bilder hinzufügen oder hierher ziehen','Add images or drop them here')); s.ok.setEnabled(bool(a))
    def accept(s):
        try: os.makedirs(s.o.text(),exist_ok=True); assert os.access(s.o.text(),os.W_OK)
        except Exception: QMessageBox.warning(s,APP,T('In diesen Ordner kann nicht geschrieben werden.','This folder is not writable.')); return
        super().accept()
    def result_(s): return dict(groups=s.g,look=s.k.currentData(),fmt=s.f.currentData(),q=s.q.value(),out=s.o.text())
def about(p):
    d=QDialog(p); d.setWindowTitle(T(f'Über {APP}',f'About {APP}')); h=QHBoxLayout(d); h.setContentsMargins(24,24,28,20); h.setSpacing(22); i=QLabel(); i.setPixmap(QIcon(os.path.join(PS.HERE,'data','hdrminator.svg')).pixmap(QSize(104,104))); h.addWidget(i,0,Qt.AlignTop); v=QVBoxLayout(); h.addLayout(v); t=QLabel(APP); t.setObjectName('h1'); v.addWidget(t); v.addWidget(QLabel('Version '+VERSION)); b=QLabel(T('Ein Projekt von Sascha Pape','A project by Sascha Pape')); b.setObjectName('brand'); b.setStyleSheet('padding:0'); v.addWidget(b); q=QLabel(T('HDR-Fotobearbeitung mit lokaler KI. Die Bilder verlassen diesen Computer nicht.','HDR photo editing with local AI. Your images never leave this computer.')); q.setWordWrap(True); q.setMinimumWidth(330); v.addWidget(q); v.addWidget(QLabel('© 2026 Sascha Pape')); g=QLabel(T('Freie Software unter der GNU GPL Version 3, ohne jede Gewährleistung. Details unter „Hilfe“ → „Lizenzen und Quellen“.','Free software under the GNU GPL version 3, with absolutely no warranty. See “Help” → “Licenses and sources”.')); g.setObjectName('dim'); g.setWordWrap(True); v.addWidget(g); r=QHBoxLayout(); c=QPushButton(icons.cup(),''); c.setIconSize(QSize(26,26)); c.setToolTip(T('Kaffee spendieren über PayPal','Buy a coffee via PayPal')); c.setAccessibleName(T('Kaffee spendieren','Buy a coffee')); c.clicked.connect(p.donate); r.addWidget(c); r.addStretch(1); o=QPushButton(T('Schließen','Close')); o.setDefault(True); o.clicked.connect(d.accept); r.addWidget(o); v.addSpacing(8); v.addLayout(r); d.exec()
def _text(p,title,f):
    d=QDialog(p); d.setWindowTitle(title); d.resize(720,600); v=QVBoxLayout(d); t=QTextBrowser(); t.setOpenExternalLinks(True); t.setMarkdown(open(os.path.join(PS.HERE,'data',f),encoding='utf8').read()); v.addWidget(t); o=QPushButton(T('Schließen','Close')); o.clicked.connect(d.accept); v.addWidget(o,0,Qt.AlignRight); d.exec()
def licenses(p): _text(p,T('Lizenzen und Quellen','Licenses and sources'),'LIZENZEN.md')
def helpdlg(p): _text(p,T('Kurzanleitung','Quick guide'),T('ANLEITUNG.md','GUIDE.md'))

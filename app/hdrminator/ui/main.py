# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import os,sys,json,math
from PySide6.QtCore import Qt,QTimer,QSize,QUrl,QSettings,QLocale,QByteArray,QTranslator,QLibraryInfo,QPointF
from PySide6.QtGui import QAction,QKeySequence,QIcon,QPixmap,QDesktopServices,QPalette,QColor,QActionGroup,QShortcut,QImage
from PySide6.QtWidgets import *
from .. import VERSION,APP,DONATE
from ..engine import io,core,ai,presets as PS,params as PR,merge
from . import widgets as W,icons,theme,filedlg
from .widgets import T
from .work import GpuThread,Tasks
from .dialogs import MergeDialog,ExportDialog,BatchDialog,about,licenses,helpdlg
DATA=os.path.join(PS.HERE,'data')
class Main(QMainWindow):
    def __init__(s,cfg):
        super().__init__(); s.cfg=cfg; s.doc=None; s.P=PR.defaults(); s.und=[];s.red=[];s.saved=dict(s.P); s.path=None; s.srcs=None; s.dirty=False; s.look=''; s.maskv=0; s.gpuname='';s.gpus=[]; s.needbefore=True; s.thumbdoc=None; s.dir=cfg.get('dir') or os.path.expanduser('~'); s.pending=[]; s.geo=[]
        s.gpu=None; s.tasks=Tasks(); s.tasks.progress.connect(s.on_progress); s.tasks.done.connect(s.on_done); s.tasks.error.connect(s.on_error)
        s.vt=QTimer(s,singleShot=True,interval=12); s.vt.timeout.connect(s.request); s.ht=QTimer(s,singleShot=True,interval=450); s.ht.timeout.connect(s.snapshot)
        s.setWindowIcon(QIcon(os.path.join(DATA,'hdrminator.svg'))); s.resize(1480,920); s.build(); s.start_gpu()
        g=cfg.get('geo'); 
        if g: s.restoreGeometry(QByteArray.fromBase64(g.encode()))
    # ---------- Aufbau ----------
    def act(s,de,en,f,ic=None,key=None,chk=False,tip=None):
        a=QAction(T(de,en),s); 
        if ic: a.setIcon(icons.icon(ic))
        if key: a.setShortcut(QKeySequence(key))
        a.setCheckable(chk); (a.toggled if chk else a.triggered).connect(f if chk else (lambda *_:f())); k=f' ({a.shortcut().toString(QKeySequence.NativeText)})' if key else ''; a.setToolTip((tip or a.text()).replace('…','')+k); return a
    def build(s):
        old=s.centralWidget(); s.menuBar().clear()
        for tb in s.findChildren(QToolBar): s.removeToolBar(tb); tb.deleteLater()
        A=s.act; s.setWindowTitle(APP)
        # Symbol und Name links neben dem Menü
        w=QWidget(s.menuBar()); w.setObjectName('appname'); h=QHBoxLayout(w); h.setContentsMargins(8,0,8,0); h.setSpacing(7); i=QLabel(); i.setPixmap(s.windowIcon().pixmap(QSize(20,20),s.devicePixelRatioF())); h.addWidget(i); h.addWidget(QLabel(APP))
        alt=s.menuBar().cornerWidget(Qt.TopLeftCorner); s.menuBar().setCornerWidget(w,Qt.TopLeftCorner); w.show(); alt and alt.deleteLater()
        s.a_open=A('Öffnen…','Open…',s.open,'open','Ctrl+O',tip=T('Foto oder RAW öffnen','Open photo or RAW')); s.a_merge=A('Belichtungsreihe zu HDR…','Merge bracket to HDR…',s.merge,'hdr','Ctrl+H',tip=T('Mehrere Belichtungen zu einem HDR-Bild verrechnen','Merge several exposures into one HDR image')); s.a_exp=A('Exportieren…','Export…',s.export,'export','Ctrl+E',tip=T('Als JPEG, PNG, TIFF oder DNG speichern','Save as JPEG, PNG, TIFF or DNG')); s.a_batch=A('Stapelverarbeitung…','Batch processing…',s.batch,'batch','Ctrl+B')
        s.a_save=A('Projekt speichern…','Save project…',s.save_project,'save','Ctrl+S'); s.a_und=A('Rückgängig','Undo',s.undo,'undo','Ctrl+Z'); s.a_red=A('Wiederholen','Redo',s.redo,'redo','Ctrl+Shift+Z'); s.a_reset=A('Alle Regler zurücksetzen','Reset all sliders',s.reset,'reset','Ctrl+R')
        s.a_ai=A('KI-Automatik','AI auto',s.auto,'ai','Ctrl+I',tip=T('Die KI erkennt die Szene und stellt die Regler passend ein','The AI detects the scene and sets the sliders accordingly'))
        s.a_crop=A('Zuschneiden','Crop',s.crop,'crop','C'); s.a_rl=A('Nach links drehen','Rotate left',lambda:s.geom('L'),'rotl','Ctrl+Left'); s.a_rr=A('Nach rechts drehen','Rotate right',lambda:s.geom('R'),'rotr','Ctrl+Right'); s.a_fl=A('Spiegeln','Flip',lambda:s.geom('F'),'flip')
        s.a_fit=A('Einpassen','Fit',lambda:s.v.set_zoom(0),'fit','Ctrl+0'); s.a_one=A('100 %','100 %',lambda:s.v.set_zoom(1/s.v.devicePixelRatioF()),'one','Ctrl+1'); s.a_in=A('Vergrößern','Zoom in',lambda:s.v.size_ and s.v.set_zoom(s.v.scale()*1.35),'plus','Ctrl++'); s.a_out=A('Verkleinern','Zoom out',lambda:s.v.size_ and s.v.set_zoom(s.v.scale()/1.35),'minus','Ctrl+-')
        g=QActionGroup(s); s.modes={}
        for m,de,en,ic,k,tde,ten in(('split','Vergleich','Compare','split','1','Vorher und Nachher mit Schieberegler','Before and after with slider'),('before','Vorher','Before','before','2','Nur das Original zeigen','Show original only'),('after','Nachher','After','after','3','Nur das Ergebnis zeigen','Show result only')):
            a=A(de,en,lambda on,m=m:on and s.set_mode(m),ic,k,True,T(tde,ten)); g.addAction(a); s.modes[m]=a
        s.a_ms=A('KI-Maske Himmel zeigen','Show AI sky mask',lambda on:s.set_mask(1,on),'mask',chk=True); s.a_mm=A('KI-Maske Milchstraße zeigen','Show AI Milky Way mask',lambda on:s.set_mask(2,on),'milky',chk=True)
        mb=s.menuBar(); f=mb.addMenu(T('&Datei','&File')); f.addActions([s.a_open,s.a_merge,s.a_batch]); f.addSeparator(); f.addAction(A('Projekt öffnen…','Open project…',s.open_project)); f.addAction(s.a_save); f.addSeparator(); f.addAction(s.a_exp); f.addSeparator(); f.addAction(A('Beenden','Quit',s.close,key='Ctrl+Q'))
        e=mb.addMenu(T('&Bearbeiten','&Edit')); e.addActions([s.a_und,s.a_red]); e.addSeparator(); e.addAction(s.a_reset); e.addAction(A('Einstellungen kopieren','Copy settings',s.copy,key='Ctrl+Shift+C')); s.a_paste=A('Einstellungen einfügen','Paste settings',s.paste,key='Ctrl+Shift+V'); e.addAction(s.a_paste); e.addSeparator(); e.addActions([s.a_crop,s.a_rl,s.a_rr,s.a_fl]); s.a_orig=A('Originalbild wiederherstellen','Restore original image',s.restore); e.addAction(s.a_orig)
        v=mb.addMenu(T('&Ansicht','&View')); v.addActions(list(s.modes.values())); v.addSeparator(); v.addActions([s.a_fit,s.a_one,s.a_in,s.a_out]); v.addSeparator(); v.addActions([s.a_ms,s.a_mm])
        k=mb.addMenu(T('&KI','&AI')); k.addAction(s.a_ai); q=A('Beim Öffnen automatisch anwenden','Apply automatically on opening',lambda on:s.setc('auto',on),chk=True); q.setChecked(s.cfg.get('auto',True)); k.addAction(q); k.addSeparator(); s.a_info=A('Rechnet lokal auf diesem Computer','Runs locally on this computer',lambda:None); s.a_info.setEnabled(False); k.addAction(s.a_info)
        l=mb.addMenu(T('&Looks','&Looks')); l.addAction(A('Aktuellen Look speichern…','Save current look…',s.save_look)); l.addAction(A('Look-Datei importieren…','Import look file…',s.import_look)); l.addSeparator(); l.addAction(A('.cube-LUT hinzufügen…','Add .cube LUT…',s.add_lut,'plus')); l.addAction(A('Ordner der eigenen LUTs öffnen','Open folder of my LUTs',lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(PS.userdir('luts')))))
        x=mb.addMenu(T('&Extras','&Extras')); lm=x.addMenu(T('Sprache','Language')); lg=QActionGroup(s)
        for c,n in(('de','Deutsch'),('en','English')):
            a=QAction(n,s,checkable=True,checked=W.LANG==c); lg.addAction(a); lm.addAction(a); a.triggered.connect(lambda _,c=c:s.set_lang(c))
        s.gm=x.addMenu(T('Grafikkarte','Graphics card')); s.fill_gpu()
        h=mb.addMenu(T('&Hilfe','&Help')); h.addAction(A('Kurzanleitung','Quick guide',lambda:helpdlg(s),key='F1')); h.addAction(A('Lizenzen und Quellen','Licenses and sources',lambda:licenses(s))); h.addSeparator(); h.addAction(A('Projekt unterstützen','Support the project',s.donate)); h.addAction(A(f'Über {APP}',f'About {APP}',lambda:about(s)))
        corner=s.corner=QLabel(T('Ein Projekt von Sascha Pape','A project by Sascha Pape')); corner.setObjectName('brand'); corner.setContentsMargins(0,7,0,0); corner.setMinimumWidth(corner.sizeHint().width()+24); mb.setCornerWidget(corner,Qt.TopRightCorner); corner.show()
        t=QToolBar(); t.setMovable(False); t.setIconSize(QSize(20,20)); t.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); t.setContextMenuPolicy(Qt.PreventContextMenu); s.addToolBar(t)
        def add(a,text=False):
            t.addAction(a); b=t.widgetForAction(a); b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if text else Qt.ToolButtonIconOnly); return b
        for a in(s.a_open,s.a_merge,s.a_exp): add(a,True)
        s.a_merge.setIconText(T('HDR-Reihe','HDR merge')); s.a_open.setIconText(T('Öffnen','Open')); s.a_exp.setIconText(T('Export','Export')); t.addSeparator()
        for a in(s.a_und,s.a_red): add(a)
        t.addSeparator(); add(s.a_ai,True); s.b_mw=QToolButton(); s.b_mw.setCheckable(True); s.b_mw.setIcon(icons.icon('milky')); s.b_mw.setText(T('Milchstraße','Milky Way')); s.b_mw.setToolButtonStyle(Qt.ToolButtonTextBesideIcon); s.b_mw.setToolTip(T('Milchstraßenmodus ein- oder ausschalten','Toggle Milky Way mode')); s.b_mw.clicked.connect(s.toggle_mw); t.addWidget(s.b_mw); t.addSeparator()
        for a in(s.a_crop,s.a_rl,s.a_rr): add(a)
        sp=QWidget(); sp.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred); t.addWidget(sp)
        for a in s.modes.values(): add(a)
        t.addSeparator()
        for a in(s.a_fit,s.a_one): add(a)
        t.addSeparator(); c=QToolButton(); c.setIcon(icons.cup()); c.setIconSize(QSize(28,28)); c.setToolTip(T('Gefällt dir HDRminator? Spendiere einen Kaffee über PayPal.','Do you like HDRminator? Buy a coffee via PayPal.')); c.setAccessibleName(T('Kaffee spendieren','Buy a coffee')); c.setCursor(Qt.PointingHandCursor); c.clicked.connect(s.donate); t.addWidget(c)
        # Mitte
        root=QWidget(); root.setObjectName('root'); hb=QHBoxLayout(root); hb.setContentsMargins(0,0,0,0); hb.setSpacing(0); left=QVBoxLayout(); left.setSpacing(0); hb.addLayout(left,1)
        s.v=W.Viewer(); s.v.hint=T('Foto hierher ziehen oder „Öffnen“ wählen.\nMehrere Belichtungen? „HDR-Reihe“ verrechnet sie zu einem HDR-Bild.','Drop a photo here or choose “Open”.\nSeveral exposures? “HDR merge” combines them into one HDR image.'); left.addWidget(s.v,1); s.v.viewChanged.connect(s.view_changed); s.v.dropped.connect(s.open_paths)
        bar=QWidget(); bar.setObjectName('strip'); bl=QHBoxLayout(bar); bl.setContentsMargins(14,6,14,6); s.lb=QLabel(T('Vorher','Before')); s.la=QLabel(T('Nachher','After')); s.ss=W.Slide(None); s.ss.setRange(0,1000); s.ss.setValue(500); s.ss.setAccessibleName(T('Vorher-Nachher-Regler','Before/after slider')); s.ss.setToolTip(T('Trennlinie zwischen Vorher und Nachher verschieben','Move the divider between before and after')); s.zl=QLabel(''); s.zl.setObjectName('dim'); s.zl.setMinimumWidth(56); s.zl.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        for w,st in((s.lb,0),(s.ss,1),(s.la,0),(s.zl,0)): bl.addWidget(w,st)
        s.ss.valueChanged.connect(lambda v:s.v.set_split(v/1000)); s.v.splitChanged.connect(lambda v:(s.ss.blockSignals(True),s.ss.setValue(v),s.ss.blockSignals(False),s.ss.update())); left.addWidget(bar); s.cmpbar=bar
        s.cropbar=QWidget(); s.cropbar.setObjectName('strip'); cb=QHBoxLayout(s.cropbar); cb.setContentsMargins(14,6,14,6); cb.addWidget(QLabel(T('Seitenverhältnis','Aspect ratio'))); s.casp=QComboBox(); s.casp.addItem(T('Frei','Free'),None); s.casp.addItem(T('Original','Original'),'o')
        for n,q in(('3:2',1.5),('4:3',4/3),('16:9',16/9),('1:1',1.),('5:4',1.25),('2:3',2/3),('3:4',.75),('9:16',9/16),('2:1',2.)): s.casp.addItem(n,q)
        s.casp.currentIndexChanged.connect(lambda *_:s.v.set_aspect((s.doc.size[0]/s.doc.size[1]) if s.casp.currentData()=='o' else s.casp.currentData())); cb.addWidget(s.casp); cb.addStretch(1); b1=QPushButton(T('Abbrechen','Cancel')); b1.clicked.connect(lambda:s.end_crop(False)); b2=QPushButton(T('Zuschneiden','Crop')); b2.setObjectName('main'); b2.clicked.connect(lambda:s.end_crop(True)); cb.addWidget(b1); cb.addWidget(b2); s.cropbar.hide(); left.addWidget(s.cropbar)
        st=QWidget(); st.setObjectName('strip'); sl=QVBoxLayout(st); sl.setContentsMargins(8,4,8,4); sl.setSpacing(4); top=QHBoxLayout(); sl.addLayout(top); top.addWidget(QLabel(T('Looks','Looks'))); s.cat=QComboBox(); s.cat.addItem(T('Alle','All'),'*')
        for kk,de,en in PS.CATS[1:]: s.cat.addItem(T(de,en),kk)
        s.cat.addItem(T('Eigene Looks','My looks'),'user'); s.cat.currentIndexChanged.connect(s.fill_looks); top.addWidget(s.cat); top.addStretch(1); sb=QPushButton(T('Look speichern','Save look')); sb.clicked.connect(s.save_look); top.addWidget(sb)
        s.ls=QListWidget(); s.ls.setViewMode(QListView.IconMode); s.ls.setFlow(QListView.LeftToRight); s.ls.setWrapping(False); s.ls.setMovement(QListView.Static); s.ls.setIconSize(QSize(132,88)); s.ls.setGridSize(QSize(148,122)); s.ls.setFixedHeight(140); s.ls.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel); s.ls.setUniformItemSizes(True); s.ls.setAccessibleName('Looks'); s.ls.setTextElideMode(Qt.ElideRight); s.ls.itemClicked.connect(s.pick_look); s.ls.itemActivated.connect(s.pick_look); s.ls.setContextMenuPolicy(Qt.CustomContextMenu); s.ls.customContextMenuRequested.connect(s.look_menu); s.ls.wheelEvent=lambda e:s.ls.horizontalScrollBar().setValue(s.ls.horizontalScrollBar().value()-e.angleDelta().y()-e.angleDelta().x()); sl.addWidget(s.ls); left.addWidget(st)
        # Regler
        side=QWidget(); side.setObjectName('side'); side.setFixedWidth(330); sv=QVBoxLayout(side); sv.setContentsMargins(0,0,0,0); sv.setSpacing(0); s.hi=W.Hist(); hw=QWidget(); hl=QVBoxLayout(hw); hl.setContentsMargins(10,10,10,6); hl.addWidget(s.hi); s.sc=QLabel(T('Kein Bild geöffnet','No image open')); s.sc.setObjectName('dim'); s.sc.setWordWrap(True); hl.addWidget(s.sc); sv.addWidget(hw); sa=QScrollArea(); sa.setWidgetResizable(True); sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); inner=QWidget(); inner.setObjectName('side'); iv=QVBoxLayout(inner); iv.setContentsMargins(0,0,0,20); iv.setSpacing(0); sa.setWidget(inner); sv.addWidget(sa,1); hb.addWidget(side); s.rows={}; s.groups={}; opened=s.cfg.get('open',['ki','basis','struktur'])
        for gk,de,en in PR.GROUPS:
            G=W.Group(T(de,en),gk in opened,lambda gk=gk:s.reset_group(gk)); s.groups[gk]=G; iv.addWidget(G)
            if gk=='mw':
                s.cm=QCheckBox(T('Milchstraßenmodus aktiv','Milky Way mode on')); s.cm.clicked.connect(s.toggle_mw); w=QWidget(); q=QVBoxLayout(w); q.setContentsMargins(12,2,8,4); q.addWidget(s.cm); s.ml=QLabel(''); s.ml.setObjectName('dim'); s.ml.setWordWrap(True); q.addWidget(s.ml); G.lay.addWidget(w)
            if gk=='kurve':
                s.cu=W.Curve(); s.cu.changed.connect(lambda p:s.setp('curve',[list(x) for x in p])); s.cu.done.connect(s.ht.start); G.lay.addWidget(s.cu); q=QHBoxLayout(); q.setContentsMargins(12,0,12,0)
                for n,c in((T('Gerade','Linear'),[[0,0],[1,1]]),(T('Weich','Soft'),[[0,0],[.25,.22],[.75,.79],[1,1]]),(T('Kräftig','Strong'),[[0,0],[.25,.17],[.75,.84],[1,1]])): b=QPushButton(n); b.clicked.connect(lambda _,c=c:(s.cu.set(c),s.setp('curve',[list(x) for x in c]),s.ht.start())); q.addWidget(b)
                G.lay.addLayout(q)
            if gk=='lut': s.build_lut(G)
            for p in PR.L:
                if p['g']==gk: r=W.Row(p); s.rows[p['k']]=r; r.changed.connect(s.setp); r.done.connect(s.ht.start); G.lay.addWidget(r)
        iv.addStretch(1); s.setCentralWidget(root); 
        if old: old.deleteLater()
        sbx=s.statusBar(); 
        for w in sbx.findChildren(QWidget): sbx.removeWidget(w) if isinstance(w,(QLabel,QProgressBar,QPushButton)) else None
        s.sf=QLabel(''); s.sg=QLabel(''); s.pb=QProgressBar(); s.pb.setFixedWidth(220); s.pb.setRange(0,100); s.pb.hide(); s.bc=QPushButton(T('Abbrechen','Cancel')); s.bc.setStyleSheet('padding:2px 10px'); s.bc.clicked.connect(lambda:setattr(s.tasks,'cancel',True)); s.bc.hide(); sbx.addWidget(s.sf,1); sbx.addPermanentWidget(s.pb); sbx.addPermanentWidget(s.bc); sbx.addPermanentWidget(s.sg)
        s.fill_looks(); s.modes[s.v.mode].setChecked(True); s.sync(); s.state()
    def build_lut(s,G):
        w=QWidget(); q=QVBoxLayout(w); q.setContentsMargins(12,2,8,2); r=QHBoxLayout(); q.addLayout(r); s.cl=QComboBox(); s.cl.setMaxVisibleItems(22); s.cl.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed); s.cl.setAccessibleName('LUT'); r.addWidget(s.cl,1)
        for ic,d,t in(('prev',-1,T('Vorherige LUT','Previous LUT')),('next',1,T('Nächste LUT','Next LUT'))): b=QToolButton(); b.setIcon(icons.icon(ic)); b.setToolTip(t); b.clicked.connect(lambda _,d=d:s.cl.setCurrentIndex((s.cl.currentIndex()+d)%s.cl.count())); r.addWidget(b)
        r=QHBoxLayout(); q.addLayout(r); b=QPushButton(icons.icon('plus'),T('.cube hinzufügen…','Add .cube…')); b.clicked.connect(s.add_lut); r.addWidget(b,1); s.bd=QToolButton(); s.bd.setIcon(icons.icon('trash')); s.bd.setToolTip(T('Eigene LUT entfernen','Remove my LUT')); s.bd.clicked.connect(s.del_lut); r.addWidget(s.bd); G.lay.addWidget(w); s.fill_luts(); s.cl.currentIndexChanged.connect(s.pick_lut)
    def fill_luts(s):
        s.cl.blockSignals(True); s.cl.clear(); s.cl.addItem(T('Keine LUT','No LUT'),''); L=PS.luts()
        for k in [k for k in L if k[0]=='u']+[k for k in L if k[0]=='b']: s.cl.addItem(('★ ' if k[0]=='u' else '')+k[2:].replace('-',' '),k)
        s.cl.setCurrentIndex(max(0,s.cl.findData(s.P['lut']))); s.cl.blockSignals(False); s.bd.setEnabled(s.P['lut'].startswith('u:'))
    def fill_gpu(s):
        s.gm.clear(); g=QActionGroup(s); w=s.cfg.get('gpu','')
        for n,k in [(T('Automatisch (stärkste)','Automatic (strongest)'),'')]+[(n,n) for n in s.gpus if 'llvmpipe' not in n.lower()]+[(T('Nur Prozessor','Processor only'),'cpu')]:
            a=QAction(n,s,checkable=True,checked=k==w); g.addAction(a); s.gm.addAction(a); a.triggered.connect(lambda _,k=k:(s.setc('gpu',k),QMessageBox.information(s,APP,T('Die Auswahl gilt nach dem nächsten Start.','The choice applies after the next start.'))))
    # ---------- Grafik ----------
    def start_gpu(s):
        s.gpu=GpuThread(s.cfg.get('gpu') or None); g=s.gpu; g.ready.connect(s.gpu_ready); g.failed.connect(s.gpu_failed); g.after.connect(s.got_after); g.before.connect(s.got_before); g.thumb.connect(s.got_thumb); g.note.connect(lambda t:s.sf.setText(t))
    def gpu_ready(s,n,l):
        s.gpuname=n; s.gpus=l; s.fill_gpu(); want=s.cfg.get('gpu')!='cpu'
        def f(step): return ai.setup(want)
        s.tasks.start(f,s.ai_ready); s.state()
    def ai_ready(s,d): s.aidev=d; s.state(); s.sf.setText(''); p,s.pending=s.pending,[]; s.ready=True; p and s.open_paths(p)
    ready=False; aidev=''
    def gpu_failed(s,e): QMessageBox.critical(s,APP,T('Die Grafikausgabe über OpenGL 3.3 konnte nicht gestartet werden. Bitte den Grafiktreiber (Mesa oder Nvidia) prüfen.','OpenGL 3.3 could not be started. Please check your graphics driver (Mesa or Nvidia).')+'\n\n'+e)
    def request(s):
        if not s.doc or not s.gpu: return
        v=s.v.view()
        if v: s.gpu.view(s.doc,v[0],v[1],s.P,s.maskv,0,s.needbefore); s.needbefore=False
    def view_changed(s): s.needbefore=True; s.vt.start(); s.zl.setText(f'{s.v.scale()*s.v.devicePixelRatioF()*100:.0f} %' if s.doc else '')
    def got_after(s,d,v,i,h):
        if d is s.doc:
            s.v.a=(v,i); s.v.update()
            if h: s.hi.set(h)
    def got_before(s,d,v,i):
        if d is s.doc: s.v.b=(v,i); s.v.update()
    def got_thumb(s,d,k,i):
        if d is not s.doc: return
        for r in range(s.ls.count()):
            it=s.ls.item(r)
            if it.data(Qt.UserRole)==k: it.setIcon(QIcon(QPixmap.fromImage(i))); break
    # ---------- Zustand ----------
    def setc(s,k,v): s.cfg[k]=v; save_cfg(s.cfg)
    def state(s):
        on=bool(s.doc); b=s.tasks.busy
        for a in(s.a_exp,s.a_save,s.a_ai,s.a_reset,s.a_crop,s.a_rl,s.a_rr,s.a_fl,s.a_fit,s.a_one,s.a_in,s.a_out,s.a_ms,s.a_mm,s.a_orig,s.b_mw,*s.modes.values()): a.setEnabled(on)
        for a in(s.a_crop,s.a_rl,s.a_rr,s.a_fl,s.a_orig,s.a_exp): a.setEnabled(on and not b)
        s.a_und.setEnabled(bool(s.und)); s.a_red.setEnabled(bool(s.red)); s.a_paste.setEnabled(bool(s.cfg.get('clip')) and on); s.ss.setEnabled(on and s.v.mode=='split')
        if s.gpuname: s.sg.setText(T('Bild: ','Image: ')+short(s.gpuname)+'   '+T('KI: ','AI: ')+(short(s.aidev) if s.aidev else '…')); s.sg.setToolTip(s.gpuname+'\n'+s.aidev); s.a_info.setText(T('KI rechnet lokal auf: ','AI runs locally on: ')+(short(s.aidev) if s.aidev else '…'))
        if on:
            I=s.doc.info; n=ai.CLSN[W.LANG][ai.CLS.index(I['cls'])]; w,h=s.doc.size; t=T('Erkannt: ','Detected: ')+(T('Milchstraße über Landschaft','Milky Way over landscape') if I['mw'] else n)+f' ({(I["mwp"] if I["mw"] else I["prob"])*100:.0f} %)\n{w} × {h} '+T('Pixel','pixels'); r=s.doc.img
            if getattr(r,'n',0)>1: t+='\n'+T(f'HDR aus {r.n} Aufnahmen, {r.span:.1f} Blenden Abstand',f'HDR from {r.n} exposures, {r.span:.1f} stops apart')
            s.sc.setText(t); s.ml.setText(T(f'Die KI hat eine Milchstraße erkannt ({I["mwp"]*100:.0f} %).',f'The AI found a Milky Way ({I["mwp"]*100:.0f} %).') if I['mw'] else T('Keine Milchstraße erkannt. Der Modus lässt sich trotzdem von Hand einschalten.','No Milky Way found. You can still switch the mode on manually.') if I['has_sky'] else T('Kein Himmel erkannt, der Modus hätte hier keine Wirkung.','No sky found, the mode would have no effect here.'))
    def sync(s):
        for k,r in s.rows.items(): r.set(s.P[k])
        s.cu.set(s.P['curve']); s.cm.setChecked(s.P['mw']); s.b_mw.setChecked(s.P['mw']); s.cl.blockSignals(True); s.cl.setCurrentIndex(max(0,s.cl.findData(s.P['lut']))); s.cl.blockSignals(False); s.bd.setEnabled(s.P['lut'].startswith('u:'))
        for p in PR.L:
            if p['g']=='mw': s.rows[p['k']].setEnabled(s.P['mw'])
    def setp(s,k,v):
        if s.P.get(k)==v: return
        s.P[k]=v; s.dirty=True; s.vt.start(); s.a_und.setEnabled(True)
    def snapshot(s):
        if s.P!=s.saved: s.und.append(s.saved); s.und=s.und[-200:]; s.red.clear(); s.saved=json.loads(json.dumps(s.P)); s.state()
    def apply(s,P): s.snapshot(); s.P=PR.clean(P); s.sync(); s.vt.start(); s.dirty=True; s.snapshot()
    def undo(s):
        s.snapshot()
        if s.und: s.red.append(s.saved); s.saved=s.und.pop(); s._jump()
    def redo(s):
        s.snapshot()
        if s.red: s.und.append(s.saved); s.saved=s.red.pop(); s._jump()
    def _jump(s): s.P=json.loads(json.dumps(s.saved)); s.sync(); s.vt.start(); s.state()
    def reset(s): s.apply(PR.defaults()); s.ls.clearSelection()
    def reset_group(s,g):
        P=dict(s.P)
        for p in PR.L:
            if p['g']==g: P[p['k']]=p['d']
        if g=='kurve': P['curve']=[[0,0],[1,1]]
        if g=='lut': P['lut']=''
        if g=='mw': P['mw']=False
        s.apply(P)
    def copy(s): s.setc('clip',s.P); s.state()
    def paste(s): s.cfg.get('clip') and s.apply(s.cfg['clip'])
    def auto(s):
        if s.doc: s.apply(PS.auto(s.doc.info)); s.ls.clearSelection()
    def toggle_mw(s,on):
        P=dict(s.P); P['mw']=bool(on)
        if on and not any(P[k] for k in('mwBand','mwContrast','mwColor','mwLp','mwDark','mwFg')):
            q=dict(PS.B[[b[1] for b in PS.B].index('Milchstraße natürlich')][3]); P.update({k:v for k,v in q.items() if k.startswith('mw')})
        s.apply(P)
        if on: s.groups['mw'].head.setChecked(True)
    def set_mode(s,m): s.v.mode=m; s.v.update(); s.ss.setEnabled(m=='split' and bool(s.doc))
    def set_mask(s,n,on):
        o=s.a_mm if n==1 else s.a_ms
        if on: o.blockSignals(True); o.setChecked(False); o.blockSignals(False); s.maskv=n
        else: s.maskv=0
        s.vt.start()
    def set_lang(s,c):
        if c==W.LANG: return
        s.setc('lang',c); W.LANG=c; v=s.v; qt_lang(c); keep=(v.a,v.b,v.zoom,list(v.c),v.split,v.mode); h=s.hi.h; s.cfg['open']=[k for k,g in s.groups.items() if g.head.isChecked()]; s.build(); s.thumbdoc=None
        s.v.mode=keep[5]; s.modes[keep[5]].setChecked(True)
        if s.doc: s.v.size_=s.doc.size; s.v.a,s.v.b,s.v.zoom,s.v.c,s.v.split=keep[:5]; s.ss.setValue(round(keep[4]*1000)); s.hi.set(h); s.fill_looks(); QTimer.singleShot(50,s.view_changed)
    # ---------- Looks ----------
    def looks(s):
        c=s.cat.currentData(); o=[]
        if c in('*','user'): o+=[('u:'+p,n,v) for n,v,p in PS.user_presets()]
        o+=[('b:'+b[1],T(b[1],b[2]),PS.merge_preset(None,b[3])) for b in PS.B if c in('*',b[0])]; return o
    def fill_looks(s,*_):
        s.ls.clear(); L=s.looks(); blank=QPixmap(132,88); blank.fill(QColor('#232730'))
        for k,n,v in L: i=QListWidgetItem(QIcon(blank),n); i.setData(Qt.UserRole,k); i.setData(Qt.UserRole+1,json.dumps(v)); i.setToolTip(n); i.setTextAlignment(Qt.AlignHCenter|Qt.AlignTop); i.setSizeHint(QSize(146,120)); s.ls.addItem(i)
        if not L: i=QListWidgetItem(T('Noch keine eigenen Looks','No looks yet')); i.setFlags(Qt.NoItemFlags); i.setSizeHint(QSize(220,60)); s.ls.addItem(i)
        if s.doc and s.gpu: s.gpu.cur=s.doc; s.gpu.thumbs(s.doc,[(k,v) for k,_,v in L])
    def pick_look(s,i):
        v=i.data(Qt.UserRole+1)
        if v: s.apply(json.loads(v))
    def look_menu(s,p):
        i=s.ls.itemAt(p); k=i.data(Qt.UserRole) if i else None
        if not k or k[0]!='u': return
        m=QMenu(s); a=m.addAction(T('Look löschen','Delete look')); b=m.addAction(T('Look exportieren…','Export look…')); r=m.exec(s.ls.mapToGlobal(p))
        if r is a and QMessageBox.question(s,APP,T(f'Look „{i.text()}“ löschen?',f'Delete look “{i.text()}”?'))==QMessageBox.Yes: os.remove(k[2:]); s.fill_looks()
        elif r is b:
            f,_=QFileDialog.getSaveFileName(s,T('Look exportieren','Export look'),os.path.join(s.dir,i.text()+'.hdrlook'),'HDRminator-Look (*.hdrlook)')
            if f: open(f,'wb').write(open(k[2:],'rb').read())
    def save_look(s):
        n,ok=QInputDialog.getText(s,T('Look speichern','Save look'),T('Name des Looks:','Name of the look:')); n=n.strip()
        if not ok or not n: return
        f=os.path.join(PS.userdir('presets'),''.join(c if c.isalnum() or c in ' -_' else '_' for c in n)[:80]+'.hdrlook')
        if os.path.exists(f) and QMessageBox.question(s,APP,T('Diesen Look gibt es schon. Überschreiben?','This look exists. Overwrite?'))!=QMessageBox.Yes: return
        json.dump(dict(name=n,werte=s.P),open(f,'w',encoding='utf8'),ensure_ascii=False,indent=1); s.cat.setCurrentIndex(s.cat.findData('user')); s.fill_looks(); s.sf.setText(T(f'Look „{n}“ gespeichert',f'Look “{n}” saved'))
    def import_look(s):
        fs,_=QFileDialog.getOpenFileNames(s,T('Look importieren','Import look'),s.dir,'HDRminator-Look (*.hdrlook *.dynlook)')
        for f in fs:
            try: j=json.load(open(f,encoding='utf8')); assert isinstance(j['werte'],dict); json.dump(dict(name=str(j.get('name') or os.path.basename(f)[:-8]),werte=PR.clean(j['werte'])),open(os.path.join(PS.userdir('presets'),os.path.basename(f)),'w',encoding='utf8'),ensure_ascii=False,indent=1)
            except Exception: QMessageBox.warning(s,APP,T('Keine gültige Look-Datei: ','Not a valid look file: ')+os.path.basename(f))
        if fs: s.cat.setCurrentIndex(s.cat.findData('user')); s.fill_looks()
    def pick_lut(s,*_): P=dict(s.P); P['lut']=s.cl.currentData() or ''; P['lutMix']=P['lutMix'] or 100; s.apply(P)
    def add_lut(s,files=None):
        fs=files or QFileDialog.getOpenFileNames(s,T('LUT hinzufügen','Add LUT'),s.dir,T('LUT-Dateien (*.cube *.CUBE)','LUT files (*.cube *.CUBE)'))[0]; last=None; bad=[]
        for f in fs:
            try:
                PS.parse_cube(f); n=os.path.splitext(os.path.basename(f))[0]; z=os.path.join(PS.userdir('luts'),n+'.cube'); d=open(f,'rb').read(); k=2
                while os.path.exists(z) and open(z,'rb').read()!=d: z=os.path.join(PS.userdir('luts'),f'{n} ({k}).cube'); k+=1
                open(z,'wb').write(d); last='u:'+os.path.basename(z)[:-5]
            except Exception as e: bad.append(f'{os.path.basename(f)}: {e}')
        if last: PS._cache.pop(last,None); s.fill_luts(); s.groups['lut'].head.setChecked(True); s.cl.setCurrentIndex(s.cl.findData(last)); s.sf.setText(T('LUT hinzugefügt','LUT added'))
        if bad: QMessageBox.warning(s,APP,T('Diese Dateien sind keine gültigen .cube-LUTs:','These files are not valid .cube LUTs:')+'\n\n'+'\n'.join(bad[:12]))
    def del_lut(s):
        k=s.P['lut']; p=PS.luts().get(k)
        if k.startswith('u:') and p and QMessageBox.question(s,APP,T(f'LUT „{k[2:]}“ entfernen?',f'Remove LUT “{k[2:]}”?'))==QMessageBox.Yes: os.remove(p); s.apply({**s.P,'lut':''}); s.fill_luts()
    # ---------- Dateien ----------
    def filt(s): e=' '.join(f'*{x} *{x.upper()}' for x in sorted(io.ALL)); r=' '.join(f'*{x} *{x.upper()}' for x in sorted(io.RAW)); return T(f'Alle Bilder ({e});;RAW-Dateien ({r});;JPEG (*.jpg *.jpeg *.JPG *.JPEG);;PNG (*.png *.PNG);;TIFF (*.tif *.tiff *.TIF *.TIFF)',f'All images ({e});;RAW files ({r});;JPEG (*.jpg *.jpeg *.JPG *.JPEG);;PNG (*.png *.PNG);;TIFF (*.tif *.tiff *.TIF *.TIFF)')
    def open(s):
        f,_=QFileDialog.getOpenFileName(s,T('Foto öffnen','Open photo'),s.dir,s.filt())
        if f: s.open_paths([f])
    def open_paths(s,fs):
        fs=[os.path.abspath(f) for f in fs if os.path.isfile(f)]; c=[f for f in fs if f.lower().endswith('.cube')]; p=[f for f in fs if f.lower().endswith(('.hdrm','.dyna'))]; i=[f for f in fs if os.path.splitext(f)[1].lower() in io.ALL]
        if c: s.add_lut(c)
        if not s.ready: s.pending=p[:1] or i; s.sf.setText(T('KI wird gestartet…','Starting AI…')); return
        if p: s.load_project(p[0])
        elif len(i)>1: s.merge(i)
        elif i: s.load([i[0]])
        elif fs and not c: QMessageBox.warning(s,APP,T('Dieses Dateiformat wird nicht unterstützt.','This file format is not supported.'))
    def ask(s): return not (s.doc and s.dirty and s.und) or QMessageBox.question(s,APP,T('Das aktuelle Bild wurde bearbeitet und nicht exportiert. Trotzdem fortfahren?','The current image was edited but not exported. Continue anyway?'))==QMessageBox.Yes
    def load(s,paths,opt=None,P=None,geo=None):
        if s.tasks.busy or not s.ask(): return
        s.dir=os.path.dirname(paths[0]); s.setc('dir',s.dir); opt=opt or {}
        def f(step):
            img=io.load(paths[0]) if len(paths)==1 else merge.merge(paths,progress=step,**opt)
            if img is None: return None
            if min(img.size)<16: raise io.LoadError(T('Das Bild ist zu klein','The image is too small'))
            for g in geo or []: transform(img,g)
            step(.98,'ai'); return core.make_doc(img)
        def ok(d):
            if d is None: s.sf.setText(T('Abgebrochen','Cancelled')); return
            s.srcs=(paths,opt); s.geo=list(geo or []); s.set_doc(d); s.path=None; Q=PR.clean(P) if P else (PS.auto(d.info) if s.cfg.get('auto',True) else PR.defaults()); s.P=PR.clean(Q); s.saved=json.loads(json.dumps(s.P)); s.und=[];s.red=[]; s.sync(); s.dirty=False; s.state(); s.vt.start(); s.setWindowTitle(f'{os.path.basename(paths[0])}{" +"+str(len(paths)-1) if len(paths)>1 else ""} – {APP}'); s.groups['mw'].head.setChecked(s.groups['mw'].head.isChecked() or s.P['mw'])
            w=getattr(d.img,'warn',0); s.sf.setText(T(f'{w} Aufnahme(n) konnten nicht sicher ausgerichtet werden',f'{w} exposure(s) could not be aligned reliably') if w else '')
        s.run(f,ok,T('Bild wird geladen…','Loading image…') if len(paths)==1 else T('HDR wird berechnet…','Merging HDR…'))
    def set_doc(s,d): s.doc=d; s.v.set_doc(d.size); s.needbefore=True; s.gpu.cur=d; s.fill_looks(); s.view_changed()
    def run(s,f,cb,msg): s.v.busy=msg; s.v.update(); s.pb.setValue(0); s.pb.show(); s.bc.show(); s.tasks.start(f,cb); s.state()
    def on_progress(s,f,t): s.pb.setValue(int(f*100))
    def _idle(s): s.v.busy=''; s.v.update(); s.pb.hide(); s.bc.hide()
    def on_done(s,cb,r): s._idle(); cb(r); s.state()
    def on_error(s,e): s._idle(); s.state(); QMessageBox.warning(s,APP,T('Das hat nicht geklappt:','That did not work:')+'\n\n'+e)
    def merge(s,files=None):
        d=MergeDialog(s,files or [],s.dir,s.filt())
        if d.exec()==QDialog.Accepted: s.load(d.files(),dict(do_align=d.al.isChecked(),deghost=d.dg.value()/100 if d.gh.isChecked() else 0.))
    def restore(s): s.srcs and s.load(s.srcs[0],s.srcs[1],s.P)
    def geom(s,k):
        if not s.doc or s.tasks.busy: return
        d=s.doc
        def f(step):
            i=io.Img(d.img.lin,d.img.meta,d.img.raw,d.img.name); [setattr(i,a,getattr(d.img,a)) for a in('n','span','warn') if hasattr(d.img,a)]; transform(i,k); i.build(); return core.Doc(i,ai.analyze(i,d.info['gain']))
        def ok(n): s.geo.append(k); s.dirty=True; s.set_doc(n)
        s.run(f,ok,T('Bild wird angepasst…','Adjusting image…'))
    def crop(s):
        if not s.doc: return
        s.cmpbar.hide(); s.cropbar.show(); s.casp.setCurrentIndex(0); s.v.start_crop()
    def end_crop(s,ok):
        c=s.v.crop; s.v.crop=None; s.cropbar.hide(); s.cmpbar.show(); s.v.update()
        if ok and c and (c[2]-c[0]<.999 or c[3]-c[1]<.999): s.geom([round(x,5) for x in c])
        else: s.view_changed()
    def export(s):
        if not s.doc: return
        d=ExportDialog(s,s.doc.size,s.doc.img.name or 'bild',s.dir,s.cfg)
        if d.exec()!=QDialog.Accepted: return
        o=d.result_(); s.setc('export',{k:o[k] for k in('fmt','q','size')}); doc,P=s.doc,json.loads(json.dumps(s.P))
        def f(step): return do_export(s.gpu,doc,P,o['path'],o['fmt'],o['q'],o['scale'],step)
        def ok(r): s.sf.setText(T('Gespeichert: ','Saved: ')+o['path'] if r else T('Abgebrochen','Cancelled')); s.dirty=s.dirty and not r
        s.run(f,ok,T('Export läuft…','Exporting…'))
    def batch(s):
        d=BatchDialog(s,s.dir,s.filt(),bool(s.doc))
        if d.exec()!=QDialog.Accepted: return
        o=d.result_(); cur=json.loads(json.dumps(s.P)); G=o['groups']
        def f(step):
            n=0;err=[]
            for k,g in enumerate(G):
                st=lambda f,t='',k=k:step((k+f)/len(G),t)
                try:
                    if not st(0): break
                    img=io.load(g[0]) if len(g)==1 else merge.merge(g,progress=lambda f,t='':st(f*.5))
                    if img is None: break
                    doc=core.make_doc(img); P=cur if o['look']=='cur' else PS.auto(doc.info) if o['look']=='auto' else PR.clean(o['look']); b=os.path.splitext(os.path.basename(g[0]))[0]+('_HDR' if len(g)>1 else ''); e={'jpg':'.jpg','png8':'.png','png16':'.png','tif8':'.tif','tif16':'.tif','dng':'.dng'}[o['fmt']]; p=os.path.join(o['out'],b+e); j=2
                    while os.path.exists(p): p=os.path.join(o['out'],f'{b}_{j}{e}'); j+=1
                    if not do_export(s.gpu,doc,P,p,o['fmt'],o['q'],1.,lambda f,t='':st(.5+f*.5)): break
                    n+=1
                except Exception as x: err.append(f'{os.path.basename(g[0])}: {x}')
            return n,err
        def ok(r): n,e=r; s.needbefore=True; s.vt.start(); QMessageBox.information(s,APP,T(f'{n} von {len(G)} Bildern gespeichert in\n{o["out"]}',f'{n} of {len(G)} images saved to\n{o["out"]}')+(('\n\n'+T('Nicht verarbeitet:','Not processed:')+'\n'+'\n'.join(e[:10])) if e else ''))
        s.run(f,ok,T('Stapel läuft…','Batch running…'))
    def save_project(s):
        if not s.doc or not s.srcs: return
        f,_=QFileDialog.getSaveFileName(s,T('Projekt speichern','Save project'),s.path or os.path.splitext(s.srcs[0][0])[0]+'.hdrm',T('HDRminator-Projekt (*.hdrm)','HDRminator project (*.hdrm)'))
        if not f: return
        if not f.endswith(('.hdrm','.dyna')): f+='.hdrm'
        try: json.dump(dict(programm=APP,version=VERSION,bilder=s.srcs[0],hdr=s.srcs[1],geometrie=s.geo,werte=s.P),open(f,'w',encoding='utf8'),ensure_ascii=False,indent=1); s.path=f; s.dirty=False; s.sf.setText(T('Projekt gespeichert','Project saved'))
        except OSError as e: s.on_error(str(e))
    def open_project(s):
        f,_=QFileDialog.getOpenFileName(s,T('Projekt öffnen','Open project'),s.dir,T('HDRminator-Projekt (*.hdrm *.dyna)','HDRminator project (*.hdrm *.dyna)'))
        if f: s.load_project(f)
    def load_project(s,f):
        try:
            j=json.load(open(f,encoding='utf8')); b=[]
            for p in j['bilder']:
                q=p if os.path.isfile(p) else os.path.join(os.path.dirname(f),os.path.basename(p))
                if not os.path.isfile(q): raise ValueError(T('Bild nicht gefunden: ','Image not found: ')+p)
                b.append(q)
            h={k:v for k,v in (j.get('hdr') or {}).items() if k in('do_align','deghost')}; g=[x for x in j.get('geometrie',[]) if x in('L','R','F') or (isinstance(x,list) and len(x)==4)]
        except Exception as e: s.on_error(str(e)); return
        s.load(b,h,j.get('werte'),g)
    def donate(s): QDesktopServices.openUrl(QUrl(DONATE,QUrl.StrictMode))
    def closeEvent(s,e):
        if not s.ask(): e.ignore(); return
        s.cfg['geo']=bytes(s.saveGeometry().toBase64()).decode(); s.cfg['open']=[k for k,g in s.groups.items() if g.head.isChecked()]; save_cfg(s.cfg); s.tasks.cancel=True; s.gpu.close(); e.accept()
def short(n):
    for a in('(R)','(TM)','NVIDIA Corporation ','/PCIe/SSE2'): n=n.replace(a,'')
    return T('Prozessor','Processor') if n in('CPU','') or 'llvmpipe' in n else n.split(' (')[0].strip()
def transform(img,k):
    import numpy as np
    a=img.lin
    if k=='L': a=np.rot90(a)
    elif k=='R': a=np.rot90(a,-1)
    elif k=='F': a=a[:,::-1]
    else: h,w=a.shape[:2]; x0,y0=int(k[0]*w),int(k[1]*h); a=a[y0:max(y0+16,round(k[3]*h)),x0:max(x0+16,round(k[2]*w))]
    img.lin=np.ascontiguousarray(a)
def do_export(gpu,doc,P,path,fmt,q,scale,step):
    src=core.source_for(doc,P,lambda f:step(f*.6))
    if src is None: return False
    bits={'jpg':8,'png8':8,'tif8':8}.get(fmt,16); a=gpu.call(lambda R:core.export(R,doc,P,scale,bits,lambda f:step(.6+.3*f),src))
    if a is None: return False
    step(.92); io.save(path,fmt,a,doc.img.meta,q); return step(1.) or True
def cfgpath(): return os.path.join(PS.cfg(),'einstellungen.json')
def load_cfg():
    try: j=json.load(open(cfgpath(),encoding='utf8')); return j if isinstance(j,dict) else {}
    except Exception: return {}
def save_cfg(c):
    try: json.dump(c,open(cfgpath()+'.neu','w',encoding='utf8'),ensure_ascii=False); os.replace(cfgpath()+'.neu',cfgpath())
    except OSError: pass
_tr=None
def qt_lang(c):
    global _tr
    a=QApplication.instance()
    if _tr: a.removeTranslator(_tr); _tr=None
    if c=='de':
        t=QTranslator(a)
        if t.load('qtbase_de',QLibraryInfo.path(QLibraryInfo.TranslationsPath)): a.installTranslator(t); _tr=t
def run(argv):
    QApplication.setDesktopFileName('hdrminator'); QApplication.setApplicationName(APP); QApplication.setApplicationDisplayName(APP); a=QApplication(argv); a.setStyle('Fusion'); p=QPalette()
    for r,c in((QPalette.Window,'#16181d'),(QPalette.WindowText,'#d5dae3'),(QPalette.Base,'#12141a'),(QPalette.AlternateBase,'#1c1f26'),(QPalette.Text,'#d5dae3'),(QPalette.Button,'#2c313c'),(QPalette.ButtonText,'#d5dae3'),(QPalette.Highlight,'#ffb454'),(QPalette.HighlightedText,'#1b1407'),(QPalette.ToolTipBase,'#2a2f3a'),(QPalette.ToolTipText,'#e8ebf0'),(QPalette.Link,'#ffb454'),(QPalette.PlaceholderText,'#7d8595')): p.setColor(r,QColor(c))
    a.setPalette(p); a.setStyleSheet(theme.QSS.replace('@ARROW',os.path.join(DATA,'pfeil.svg').replace('\\','/'))); c=load_cfg(); filedlg.install(); W.LANG=c.get('lang') or ('de' if QLocale.system().language()==QLocale.German else 'en'); qt_lang(W.LANG); w=Main(c); f=[x for x in argv[1:] if not x.startswith('-')]; w.showMaximized()
    if f: w.open_paths(f)
    return a.exec()

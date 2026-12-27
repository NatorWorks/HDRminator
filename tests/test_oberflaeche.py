# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import sys,os,json,shutil,time,traceback; sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else 'app')
os.environ['XDG_CONFIG_HOME']='/tmp/t4cfg'; shutil.rmtree('/tmp/t4cfg',ignore_errors=True); os.makedirs('/tmp/t4cfg/hdrminator'); shutil.rmtree('/tmp/t4o',ignore_errors=True); os.makedirs('/tmp/t4o')
open('/tmp/t4cfg/hdrminator/einstellungen.json','w').write('{"lang":"de"}')
from PySide6.QtWidgets import *; from PySide6.QtCore import *; from PySide6.QtGui import *

from hdrminator.ui import main as M,dialogs,theme,widgets as W
from hdrminator.engine import io,presets as PS,params as PR
import numpy as np
bad=0; box=[]
def ck(n,c,x=''):
    global bad; bad+=not c; print('OK  ' if c else 'FAIL',n,x,flush=True)
for f in('warning','information','critical'): setattr(QMessageBox,f,staticmethod(lambda p,t,m,*a,f=f:box.append((f,m)) or QMessageBox.Ok))
QMessageBox.question=staticmethod(lambda *a:QMessageBox.Yes)
sys.excepthook=lambda *e:(traceback.print_exception(*e),ck('Ausnahme',False))
A=QApplication([]); A.setStyle('Fusion'); A.setStyleSheet(theme.QSS.replace('@ARROW','')); W.LANG='de'; w=M.Main(M.load_cfg()); w.show()
def wait(c,t=90):
    e=time.time()+t
    while time.time()<e:
        A.processEvents(QEventLoop.AllEvents,20)
        if c(): return True
        time.sleep(.005)
    return False
def idle(t=120): r=wait(lambda:not w.tasks.busy and w.gpu.q.empty() and w.ready and not w.v.busy,t); wait(lambda:False,.25); return r
ck('Start',idle(),(w.gpuname,w.aidev))
w.open_paths(['ph/0105.jpg']); ck('Laden',wait(lambda:w.doc is not None and w.v.a is not None) and idle()); ck('KI-Automatik',w.P['ai']>0,w.doc.info['cls']); ck('Vorher da',w.v.b is not None); ck('Histogramm',w.hi.h is not None)
wait(lambda:False,3); ck('Vorschaubilder',w.ls.count()>=40,w.ls.count()); n=len(w.und)
a=w.v.a[1].copy(); w.rows['exposure'].sl.setValue(100); wait(lambda:False,.8); ck('Regler ändert Bild',w.v.a[1]!=a); w.undo(); wait(lambda:False,.5); ck('Rückgängig',w.P['exposure']==0 and w.rows['exposure'].sl.value()==0); w.redo(); ck('Wiederholen',w.P['exposure']==100); w.undo()
w.ss.setValue(200); ck('Vergleichsregler',abs(w.v.split-.2)<.01)
for k in('before','after','split'): w.modes[k].setChecked(True); ck('Ansicht '+k,w.v.mode==k); w.grab()
w.v.set_zoom(2.); idle(); ck('Zoom',w.v.a[0]!=(0.,0.,1.,1.),w.v.a[0]); w.rows['dn'].sl.setValue(60); idle(); wait(lambda:False,2); ck('Entrauschen-Vorschau',w.doc.dn is not None); w.v.set_zoom(0); idle()
for i in range(0,w.ls.count(),4): w.pick_look(w.ls.item(i)); wait(lambda:False,.1)
idle(); ck('Looks',w.P!=PR.defaults())
open('/tmp/t4o/mein look.cube','w').write('LUT_3D_SIZE 2\n'+'\n'.join(f'{1-r} {1-g} {1-b}' for b in(0,1) for g in(0,1) for r in(0,1))); w.open_paths(['/tmp/t4o/mein look.cube']); idle(); ck('LUT per Ziehen',w.P['lut']=='u:mein look',w.P['lut']); open('/tmp/t4o/kaputt.cube','w').write('x'); w.open_paths(['/tmp/t4o/kaputt.cube']); ck('kaputte LUT gemeldet',box and 'kaputt' in box[-1][1])
for i in range(0,w.cl.count(),9): w.cl.setCurrentIndex(i); wait(lambda:False,.05)
w.toggle_mw(True); ck('MW-Schalter',w.P['mw'] and w.P['mwContrast']>0); w.toggle_mw(False)
for m in(w.a_ms,w.a_mm): m.setChecked(True); idle(); m.setChecked(False)
w.cu.set([[0,0],[.5,.6],[1,1]]); w.setp('curve',[[0,0],[.5,.6],[1,1]]); idle()
W0,H0=w.doc.size; w.geom('L'); idle(); ck('Drehen',w.doc.size==(H0,W0),w.doc.size); w.geom('R'); idle(); w.geom('F'); idle(); w.crop(); w.casp.setCurrentIndex(5); w.grab(); ck('Beschnitt 1:1',abs((w.v.crop[2]-w.v.crop[0])*W0-(w.v.crop[3]-w.v.crop[1])*H0)<2); w.end_crop(True); idle(); ck('Beschnitten',abs(w.doc.size[0]-w.doc.size[1])<=2,w.doc.size)
P=json.loads(json.dumps(w.P)); QFileDialog.getSaveFileName=staticmethod(lambda *a:('/tmp/t4o/p.hdrm','')); w.save_project(); sz=w.doc.size
QInputDialog.getText=staticmethod(lambda *a:('Test Ä/1',True)); w.save_look(); ck('Look gespeichert',len(PS.user_presets())==1 and w.ls.count()==1)
w.open_paths(['ph/0051.jpg']); idle(); wait(lambda:w.srcs[0][0].endswith('0051.jpg')); w.open_paths(['/tmp/t4o/p.hdrm']); wait(lambda:w.srcs[0][0].endswith('0105.jpg')); idle(); ck('Projekt laden',w.doc.size==sz and w.P==PR.clean(P),w.doc.size)
for k,_,x in dialogs.FM:
    QFileDialog.getSaveFileName=staticmethod(lambda *a,k=k,x=x:(f'/tmp/t4o/e_{k}{x}','')); d=dialogs.ExportDialog(w,w.doc.size,w.doc.img.name,'/tmp',w.cfg); d.f.setCurrentIndex(d.f.findData(k)); d.grab(); d.accept(); o=d.result_(); 
    class D:
        def __init__(s,*a): pass
        def exec(s): return QDialog.Accepted
        def result_(s): return o
    M.ExportDialog=D; w.export(); idle(); ck('Export '+k,os.path.exists(o['path']) and io.load(o['path']).size==sz)
b=dialogs.BatchDialog(w,'/tmp/t4o',w.filt(),True); b.l.add([os.path.abspath(f'ph/{i:04d}.jpg') for i in(6,8,640)]+['/nix']); b.o.setText('/tmp/t4o/stapel'); b.grab(); b.accept(); o2=b.result_()
class D2:
    def __init__(s,*a): pass
    def exec(s): return QDialog.Accepted
    def result_(s): return o2
M.BatchDialog=D2; box.clear(); w.batch(); idle(200); ck('Stapel',len(os.listdir('/tmp/t4o/stapel'))==3,box)
m=dialogs.MergeDialog(w,[os.path.abspath('ph/0006.jpg'),os.path.abspath('ph/0008.jpg')],'/tmp',w.filt()); m.grab(); ck('Reihe-Dialog',m.ok.isEnabled())
w.set_lang('en'); idle(); ck('Englisch',w.rows['exposure'].lab.text()=='Exposure' and w.doc is not None and w.P==PR.clean(P)); w.grab().save('/tmp/t4o/en.png'); w.set_lang('de'); idle()
box.clear(); open('/tmp/t4o/x.nef','wb').write(b'0'*5000); w.open_paths(['/tmp/t4o/x.nef']); idle(); ck('kaputtes RAW gemeldet',len(box)==1,box); ck('altes Bild bleibt',w.doc is not None); box.clear(); w.open_paths(['/tmp/t4o/mein look.txt','ph/list.txt']); ck('falsches Format',len(box)==1)
w.reset(); idle(); ck('Zurücksetzen',w.P==PR.defaults())
QDesktopServices.openUrl=staticmethod(lambda u:box.append(u.toEncoded().data().decode())); w.donate(); print(box[-1])
from PySide6.QtCore import QTimer
def closer():
    for q in A.topLevelWidgets():
        if isinstance(q,QDialog) and q.isVisible(): q.grab().save(f'/tmp/t4o/d{len(os.listdir("/tmp/t4o"))}.png'); q.accept()
for f in(M.about,M.licenses,M.helpdlg): QTimer.singleShot(400,closer); f(w)
w.close(); print('FEHLER' if bad else 'ALLES OK',bad); os._exit(bad)

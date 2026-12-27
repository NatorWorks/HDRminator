# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""Hintergrundarbeit: ein GPU-Faden und ein Faden für Laden, KI und Export."""
import threading,queue,traceback,numpy as np
from PySide6.QtCore import QObject,Signal
from PySide6.QtGui import QImage
from ..engine import core,gl
def qimg(a): h,w=a.shape[:2]; a=np.ascontiguousarray(a); return QImage(a.data,w,h,w*3,QImage.Format_RGB888).copy()
def hist(a):
    b=a[::2,::2]; o=[]
    for c in range(3): h=np.bincount(b[...,c].ravel()>>1,minlength=128).astype(float); h=np.convolve(h,[.25,.5,.25],'same'); o.append(h)
    m=np.percentile(np.stack(o)[:,2:-2],99.2)+1; return [np.minimum(1,h/m)**.75 for h in o]
class GpuThread(QObject):
    ready=Signal(str,list); failed=Signal(str); after=Signal(object,object,object,object); before=Signal(object,object,object); thumb=Signal(object,str,object); note=Signal(str)
    def __init__(s,want):
        super().__init__(); s.want=want; s.q=queue.Queue(); s.job=None; s.lk=threading.Lock(); s.R=None; s.stop=False; s.t=threading.Thread(target=s._run,daemon=True); s.t.start()
    def view(s,doc,view,size,P,mask,tag,before): 
        with s.lk:
            if s.job and s.job[0] is doc and s.job[6]: before=True
            s.job=(doc,view,size,dict(P),mask,tag,before)
        s.q.put(None)
    def call(s,f):
        """Funktion im GPU-Faden ausführen und auf das Ergebnis warten."""
        e=threading.Event(); r={}
        def g():
            try: r['v']=f(s.R)
            except BaseException as x: r['e']=x
            e.set()
        s.q.put(g)
        while not e.wait(.5):
            if not s.t.is_alive(): raise RuntimeError('Grafikkarte nicht verfügbar')
        if 'e' in r: raise r['e']
        return r['v']
    def post(s,f): s.q.put(f)
    def _run(s):
        try: s.R=gl.Renderer(s.want); s.ready.emit(s.R.name,s.R.gpus)
        except Exception as e: s.failed.emit(str(e)); return
        while not s.stop:
            f=s.q.get()
            if s.stop: break
            if f is not None:
                try: f()
                except Exception: traceback.print_exc()
            with s.lk: j,s.job=s.job,None
            if j:
                try: s._view(*j)
                except Exception as e: traceback.print_exc(); s.note.emit(str(e))
        s.R=None
    def _view(s,doc,view,size,P,mask,tag,before):
        m=s.R.maxtex; size=(min(size[0],m),min(size[1],m)); need=(P['dn'] or P['dnColor'])
        if need:
            lv,b=core.plan(s.R,doc,view,size); need=core.dn_tile(doc,lv,b,False) is None
        a=core.render_view(s.R,doc,view,size,P,mask=mask,dn=False); s.after.emit(doc,view,qimg(a),hist(a) if not mask else None)
        if before: s.before.emit(doc,view,qimg(core.render_view(s.R,doc,view,size,P,plain=True)))
        if need:
            with s.lk:
                if s.job: return
            a=core.render_view(s.R,doc,view,size,P,mask=mask); s.after.emit(doc,view,qimg(a),hist(a) if not mask else None)
    def thumbs(s,doc,items):
        def one(k,P):
            W,H=doc.size; w,h=(132,round(132*H/W)) if W/H>=1.5 else (max(20,round(88*W/H)),88); s.thumb.emit(doc,k,qimg(core.render_view(s.R,doc,(0,0,1,1),(w,h),P,dn=False)))
        for k,P in items: s.q.put(lambda k=k,P=P:one(k,P) if s.cur is doc else None)
    cur=None
    def close(s): s.stop=True; s.q.put(None); s.t.join(3)
class Tasks(QObject):
    progress=Signal(float,str); done=Signal(object,object); error=Signal(str)
    def __init__(s): super().__init__(); s.q=queue.Queue(); s.cancel=False; s.busy=False; s.t=threading.Thread(target=s._run,daemon=True); s.t.start()
    def start(s,f,cb): s.cancel=False; s.busy=True; s.q.put((f,cb))
    def _run(s):
        while True:
            f,cb=s.q.get()
            try: r=f(s.step)
            except MemoryError: s.error.emit('Zu wenig Arbeitsspeicher für dieses Bild'); s.busy=False; continue
            except Exception as e: traceback.print_exc(); s.error.emit(str(e) or type(e).__name__); s.busy=False; continue
            s.busy=False; s.done.emit(cb,r)
    def step(s,f,t=''): s.progress.emit(f,t); return not s.cancel

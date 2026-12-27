# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""Belichtungsreihen: ausrichten, Geisterbilder unterdrücken, zu echtem HDR verrechnen."""
import numpy as np,cv2,math
from . import io
LW=io.np.array([.2126,.7152,.0722],np.float32)
def _g(a,n=1400):
    h,w=a.shape[:2]; k=min(1,n/max(h,w)); s=max(1,int(1/k/2)); return cv2.resize(a[::s,::s].astype(np.float32)@LW,(round(w*k),round(h*k)),interpolation=cv2.INTER_AREA)
def _norm(g):
    e=np.log2(g+1e-4); m=cv2.GaussianBlur(e,(0,0),12); s=np.sqrt(cv2.GaussianBlur((e-m)**2,(0,0),12))+.12; return np.clip((e-m)/s*42+128,0,255).astype(np.uint8)
def align(ref,mov):
    """Homographie mov->ref in normierten Koordinaten oder None, wenn nicht sicher bestimmbar."""
    a,b=_norm(ref),_norm(mov); o=cv2.ORB_create(5000,1.2,8,fastThreshold=8); ka,da=o.detectAndCompute(a,None); kb,db=o.detectAndCompute(b,None)
    if da is None or db is None or len(ka)<30 or len(kb)<30: return None
    m=cv2.BFMatcher(cv2.NORM_HAMMING,crossCheck=True).match(db,da)
    if len(m)<25: return None
    d=np.float32([kb[q.queryIdx].pt for q in m]);r=np.float32([ka[q.trainIdx].pt for q in m]); H,ok=cv2.findHomography(d,r,cv2.RANSAC,2.)
    if H is None or ok.sum()<max(20,.12*len(m)): return None
    h,w=a.shape; c=np.float32([[[0,0],[w,0],[w,h],[0,h]]]); q=cv2.perspectiveTransform(c,H)[0]-c[0]
    if np.abs(q).max()>.14*max(h,w): return None
    if np.abs(q).max()<.35: return np.eye(3)
    return H
def ratios(imgs):
    """Belichtung jedes Bildes relativ zum ersten (Faktor). Aufnahmedaten zuerst, Messung zur Kontrolle."""
    ev=[io.ev100(i.meta) for i in imgs]; g=[_g(i.lin,700) for i in imgs]; o=[1.]
    for k in range(1,len(imgs)):
        a,b=g[k-1],g[k]; e=None
        if a.shape==b.shape:
            m=(a>.004)&(b>.004)&(a<.8)&(b<.8)
            if m.sum()>400: e=float(np.median(np.log2(b[m]/a[m])))
        x=ev[k]-ev[k-1] if ev[k] is not None and ev[k-1] is not None else None
        d=x if x is not None and (e is None or abs(x-e)<.8) else (e if e is not None else (x or 0.)); o.append(o[-1]*2**d)
    return o
def merge(paths=None,imgs=None,do_align=True,deghost=.6,progress=None):
    P=progress or (lambda f,t:True)
    if imgs is None:
        imgs=[]
        for k,p in enumerate(paths):
            if P(.45*k/len(paths),'load') is False: return None
            imgs.append(io.load(p))
    if len(imgs)==1: return imgs[0]
    sz=imgs[0].lin.shape
    for i in imgs:
        if i.lin.shape!=sz: raise io.LoadError('Die Bilder der Reihe haben verschiedene Größen oder Ausrichtungen')
    R=ratios(imgs); q=sorted(range(len(imgs)),key=lambda k:R[k]); imgs=[imgs[k] for k in q];R=[R[k] for k in q]
    # Bezugsbild: am besten belichtet (wenig abgesoffen, wenig ausgebrannt)
    sc=[]
    for i in imgs: g=_g(i.lin,500); sc.append(((g>.02)&(g<.85)).mean()-.5*(i.lin[::16,::16].max(2)>.97).mean())
    r=int(np.argmax(sc)); H=[None]*len(imgs); warn=0; h,w=sz[:2]
    if do_align:
        gs=[_g(i.lin) for i in imgs]; 
        for k in range(len(imgs)):
            P(.45+.2*k/len(imgs),'align')
            if k==r: continue
            # über Nachbarn zum Bezugsbild ketten, benachbarte Belichtungen passen am besten
            M=align(gs[r],gs[k])
            if M is None:
                s=1 if k<r else -1; M=np.eye(3); j=k
                while j!=r:
                    N=align(gs[j+s],gs[j])
                    if N is None: M=None; break
                    M=N@M; j+=s
            if M is None: warn+=1; continue
            if np.allclose(M,np.eye(3)): continue
            sh,sw=gs[k].shape; S=np.diag([w/sw,h/sh,1.]); H[k]=np.linalg.inv(S@M@np.linalg.inv(S))
        del gs
    raw=any(i.raw for i in imgs); clip=.92 if raw else .96; ref=R[r]; out=np.empty(sz,np.float16); ST=256
    for y in range(0,h,ST):
        if P(.65+.33*y/h,'merge') is False: return None
        n=min(ST,h-y); yy,xx=np.mgrid[y:y+n,0:w].astype(np.float32); acc=0;ws=0; V=[]
        for k,i in enumerate(imgs):
            if H[k] is None: a=i.lin[y:y+n].astype(np.float32); inside=None
            else:
                M=H[k]; d=M[2,0]*xx+M[2,1]*yy+M[2,2]; mx=((M[0,0]*xx+M[0,1]*yy+M[0,2])/d).astype(np.float32); my=((M[1,0]*xx+M[1,1]*yy+M[1,2])/d).astype(np.float32)
                y0=int(np.clip(my.min()-3,0,h-1)); y1=int(np.clip(my.max()+4,y0+1,h)); a=_remap(i.lin[y0:y1].astype(np.float32),mx,my-y0); inside=((mx>1)&(my>1)&(mx<w-2)&(my<h-2)).astype(np.float32)
            V.append((a,inside))
        base=V[r][0]*(1/1.); bmax=base.max(2); 
        for k,(a,ins) in enumerate(V):
            f=R[k]/ref; mx=a.max(2); w1=np.clip((clip-mx)/.12,0,1); w1=w1*w1*(3-2*w1)
            # Rauschoptimal: lange Belichtungen zählen stärker, sehr dunkle Werte weniger
            wt=w1*f*np.clip(mx/.004,.02,1)
            if k==0: wt=np.maximum(wt,1e-4*f)               # kürzeste Belichtung füllt ausgebrannte Stellen
            e=a/f
            if deghost>0 and k!=r:
                Yb=cv2.blur(base@LW,(5,5)); Ye=cv2.blur(e@LW,(5,5)); valid=np.clip((clip-cv2.dilate(bmax,np.ones((5,5),np.uint8)))/.15,0,1)*np.clip((np.maximum(Yb,Ye)-.0008)/.0015,0,1); dlt=np.abs(np.log2((Ye+.001)/(Yb+.001))); tol=1.15-.85*deghost; wt=wt*(1-valid*(1-np.exp(-(np.maximum(dlt-tol*.35,0)/tol)**2*2.5)))
            if k==r: wt=np.maximum(wt,2e-5)
            if ins is not None: wt=wt*ins
            acc=acc+e*wt[...,None]; ws=ws+wt
        o=acc/np.maximum(ws,1e-9)[...,None]
        # überall ausgebrannt: neutral halten statt Farbstich
        s0=V[0][0]; b=np.clip((s0.min(2)-.9)/.08,0,1)[...,None]; o=o*(1-b)+b*np.maximum(o.max(2,keepdims=True),(1/(R[0]/ref)))
        out[y:y+n]=np.clip(o,0,6e4)
    m=dict(imgs[r].meta); res=io.Img(out,m,raw=True,name=imgs[r].name); res.warn=warn; res.n=len(imgs); res.span=math.log2(R[-1]/R[0]); P(1.,'done'); return res
def _remap(a,mx,my): return np.maximum(cv2.remap(a,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),0)
def groups(paths):
    """Belichtungsreihen in einem Stapel erkennen: kurz nacheinander, gleiche Kamera, verschiedene Belichtung."""
    import datetime,os
    M=[]
    for p in paths:
        m=io.read_meta(p); t=None
        try: t=datetime.datetime.strptime(m['date'],'%Y:%m:%d %H:%M:%S').timestamp()
        except Exception: pass
        M.append((p,t,io.ev100(m),m.get('model'),m.get('exp') or 0))
    M.sort(key=lambda q:(q[1] is None,q[1] or 0,os.path.basename(q[0]))); G=[]
    for q in M:
        l=G[-1] if G else None
        if l and q[1] is not None and l[-1][1] is not None and q[2] is not None and l[-1][2] is not None and q[3]==l[-1][3] and q[1]-l[-1][1]<=3+l[-1][4]+q[4] and all(abs(q[2]-z[2])>.25 for z in l) and len(l)<9: l.append(q)
        else: G.append([q])
    return [[q[0] for q in g] for g in G]

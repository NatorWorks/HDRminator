# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""Lokale KI. Beide Netze liegen im Programmordner, es gibt keinerlei Netzwerkzugriff.
DynaNet: Himmel, Milchstraßenband, Belichtungskarte, Szene.  RauschNet: Entrauschen.
Rechnet über Vulkan auf Intel-, AMD- und Nvidia-Karten, sonst auf dem Prozessor."""
import os,sys,json,subprocess,numpy as np,cv2
from .presets import HERE,cfg
CLS=['landschaft','sonnenuntergang','sternenhimmel','nacht','architektur','motiv']
CLSN={'de':['Landschaft','Sonnenauf- oder -untergang','Sternenhimmel','Nachtaufnahme','Architektur','Motiv'],'en':['Landscape','Sunrise or sunset','Starry sky','Night scene','Architecture','Subject']}
LW=np.array([.2126,.7152,.0722],np.float32)
_nets={}; device='CPU'; use_gpu=False
def _env():
    e=dict(os.environ); e['PYTHONPATH']=os.path.dirname(HERE)+os.pathsep+e.get('PYTHONPATH',''); return e
def probe():
    """In einem eigenen Prozess prüfen, damit ein fehlerhafter Treiber nie das Programm mitreißt."""
    try:
        r=subprocess.run([sys.executable,'-m','hdrminator.engine.ai'],capture_output=True,text=True,timeout=60,env=_env())
        for z in r.stdout.splitlines():
            if z.startswith('{"gpu"'): return json.loads(z)
    except Exception: pass
    return dict(gpu=-1,name='')
def setup(gpu=True):
    global use_gpu,device
    import ncnn
    _nets.clear(); use_gpu=False; device='CPU'
    if gpu:
        q=probe()
        if q['gpu']>=0: use_gpu=q['gpu']+1; device=q['name']
    return device
def _best():
    import ncnn
    b=(-1,'',-1)
    for i in range(ncnn.get_gpu_count()):
        g=ncnn.get_gpu_info(i); t=g.type()          # 0 = eigene Karte, 1 = integriert, 2 = virtuell, 3 = CPU
        s={0:3,1:2,2:1}.get(t,-1)
        if s>b[2]: b=(i,g.device_name(),s)
    return b[:2]
def net(n):
    if n not in _nets:
        import ncnn
        x=ncnn.Net(); x.opt.num_threads=max(1,min(8,(os.cpu_count() or 2)))
        if use_gpu: x.opt.use_vulkan_compute=True; x.set_vulkan_device(use_gpu-1)
        d=os.path.join(HERE,'data','ki',n)
        if x.load_param(d+'.param') or x.load_model(d+'.bin'): raise RuntimeError('KI-Modell fehlt: '+n)
        _nets[n]=x
    return _nets[n]
def run(n,x,outs):
    import ncnn
    x=np.ascontiguousarray(x,np.float32); m0=ncnn.Mat(x).clone()      # ncnn verweist sonst nur auf den fremden Speicher
    ex=net(n).create_extractor(); ex.input('in0',m0); r=[]
    for o in outs:
        c,m=ex.extract(o)
        if c: raise RuntimeError('KI-Berechnung fehlgeschlagen')
        r.append(np.array(m,np.float32))
    return r
def encode(x):
    Y=np.clip(x@LW,1e-5,None); k=float(np.clip(.18/np.exp(np.log(Y+2e-4).mean()),.02,400)); z=x*k; z=(z/(1+z))**(1/2.2)
    return np.concatenate([(z-.45)/.23,np.full(z.shape[:2]+(1,),np.log2(k)/6,np.float32)],2).astype(np.float32)
def sig(x): return 1/(1+np.exp(-np.clip(x,-30,30)))
def scene(lin):
    """lin: kleines lineares Bild. Mittel aus Original und Spiegelbild."""
    a=cv2.resize(lin,(256,256),interpolation=cv2.INTER_AREA); e=encode(np.maximum(a,0)).transpose(2,0,1); o=[run('dyna',e,('out0','out1','out2')),run('dyna',e[:,:,::-1],('out0','out1','out2'))]
    s=(sig(o[0][0])+sig(o[1][0])[:,:,::-1])/2; g=(o[0][1]+o[1][1][...,::-1])/2; l=(o[0][2]+o[1][2])/2; l=l.ravel(); p=np.exp(l[:6]-l[:6].max()); p/=p.sum()
    return s[0],s[1],g.reshape(g.shape[-2:]),p,float(sig(l[6]))
def bf(x,r): return cv2.boxFilter(x,-1,(2*r+1,2*r+1),borderType=cv2.BORDER_REFLECT)
def gfc(I,p,r,e):
    """Koeffizienten des geführten Filters: Ergebnis = a*I + b, in jeder Auflösung anwendbar."""
    mI=bf(I,r); mp=mI if p is I else bf(p,r); a=(bf(I*p,r)-mI*mp); v=bf(I*I,r)-mI*mI; a=a/(np.maximum(v,0)+e); b=mp-a*mI; return bf(a,r),bf(b,r)
def analyze(img,gain_fix=None):
    """Alle Karten, die der GPU-Kern braucht. Einmal je Bild, unabhängig von den Reglern."""
    x=np.maximum(img.proxy(1024),0); h,w=x.shape[:2]; m=max(h,w); Y=x@LW
    p99=float(np.percentile(Y,99.)); gain=1.
    if img.raw: gain=float(np.clip(.82/max(p99,1e-5),1.,4.5))
    if gain_fix: gain=gain_fix
    white=float(max(1.,np.percentile(x.max(2),99.93)*gain)); eps=.000244140625
    L=np.log2(Y+eps).astype(np.float32)
    a0,b0=gfc(L,L,max(4,m//20),.55); a1,b1=gfc(L,L,max(2,m//110),.05)
    sky,mw,g,p,pm=scene(x*gain)
    up=lambda q,k=cv2.INTER_CUBIC:cv2.resize(q,(w,h),interpolation=k)
    S=np.clip(up(sky),0,1); G=up(g).astype(np.float32)
    ga,gb=gfc(L,G,max(3,m//40),.25)
    S=np.clip((S-.5)*1.6+.5,0,1); sa,sb=gfc(L,S,max(3,m//90),.012)
    if S.mean()<.004: sa[:]=0; sb[:]=0
    # Milchstraße: Klasse, Ja/Nein-Ausgang und Bandfläche müssen zusammenpassen
    band=float((mw*sky).mean()); star=float(p[2]); is_mw=pm>.5 and star>.35 and band>.004
    M=np.clip(cv2.GaussianBlur(up(mw,cv2.INTER_LINEAR),(0,0),m/90),0,1)
    k=float(np.percentile(M*S,99.5)); M=np.clip(M/max(k,.25),0,1) if is_mw else M
    # Dunst (Dunkelkanal)
    d=cv2.erode(x.min(2),np.ones((max(3,m//68)|1,)*2,np.uint8)); q=np.percentile(d,99.9); A=x[d>=q].mean(0) if (d>=q).any() else np.ones(3); A=np.clip(A,.02,None).astype(np.float32)
    t=1-.95*cv2.erode((x/A).min(2),np.ones((max(3,m//68)|1,)*2,np.uint8)); ta,tb=gfc(L,np.clip(t,0,1).astype(np.float32),max(4,m//24),.02); T=np.clip(ta*L+tb,.05,1)
    haze=float(np.clip((.62-np.median(T[S<.5]) if (S<.5).mean()>.05 else 0)*2,0,1)); 
    glow=cv2.GaussianBlur(cv2.resize(np.minimum(x,4/gain),(max(8,w//4),max(8,h//4)),interpolation=cv2.INTER_AREA),(0,0),m/4/34)
    bg=skybg(x,S,M if is_mw else np.zeros_like(M)); 
    # Rauschmaß: robuste Streuung der feinsten Stufe in dunklen, glatten Flächen
    noise,amt=noise_level(img,gain)
    maps=dict(base=np.stack([a0,b0,a1,b1],2),gain=np.stack([ga,gb,T,T],2),mask=np.stack([sa,sb,M,M],2),glow=glow.astype(np.float32),bg=bg)
    i=int(p.argmax()); 
    maps['info']=dict(gain=gain,white=white,haze=[float(v) for v in A],noise=noise,noise_amt=amt,haze_amt=haze,cls=CLS[i],prob=float(p[i]),probs=[float(v) for v in p],mw=bool(is_mw),mwp=pm,has_sky=bool(S.mean()>.004),sky=float(S.mean()),band=band)
    return maps
def skybg(x,S,M):
    """Glatter Himmelshintergrund (Lichtverschmutzung) als Fläche 2. Ordnung, Sterne und Band ausgeklammert."""
    q=cv2.medianBlur(cv2.resize(x,(64,64),interpolation=cv2.INTER_AREA).astype(np.float32),5); s=cv2.resize(S,(64,64),interpolation=cv2.INTER_AREA); m=cv2.resize(M,(64,64),interpolation=cv2.INTER_AREA)
    yy,xx=np.mgrid[-1:1:64j,-1:1:64j].astype(np.float32); D=np.stack([np.ones_like(xx),xx,yy,xx*yy,xx**2,yy**2],2).reshape(-1,6); out=np.zeros((64,64,3),np.float32); w0=(np.where(s>.85,1.,0.)*(1-.92*m)).ravel()
    if w0.sum()<60: return out+1e-6
    ok=s>.85
    for c in range(3):
        z=np.log(q[...,c].ravel()+1e-6); w=w0.copy()
        for _ in range(5):
            W=w[:,None]*D; k=np.linalg.solve(W.T@D+np.eye(6)*w0.sum()*2e-3,W.T@z); r=z-D@k; sd=1.48*np.median(np.abs(r[w0>.3]))+1e-3 if (w0>.3).any() else 1.; w=w0*np.where(r>0,np.exp(-(r/(1.2*sd))**2),1.)
        f=(D@k).reshape(64,64); v=z.reshape(64,64); f=np.clip(f,v[ok].min(),np.percentile(v[ok],99)); out[...,c]=np.exp(f)
    return out
def noise_level(img,gain):
    a=img.lin; h,w=a.shape[:2]; ys=np.linspace(0,max(0,h-130),6).astype(int); xs=np.linspace(0,max(0,w-130),6).astype(int); R=[]
    for y in ys:
        for x in xs:
            q=a[y:y+128,x:x+128].astype(np.float32); L=np.clip(q*gain,0,1)@LW; e=np.sqrt(L); d=(e[:-1,:-1]+e[1:,1:]-e[:-1,1:]-e[1:,:-1])/2; R.append((float(np.median(np.abs(d))*1.48),float(L.mean())))
    R.sort(); s=float(np.mean([r[0] for r in R[:12]])); 
    # Helligkeit (log2), bei der das Rauschen etwa 12 % des Signals erreicht
    y=(2*s/.12)**2/gain; return float(np.log2(y+.00025)),float(np.clip((s-.006)/.04,0,1))
# ---------- Entrauschen ----------
TILE=512; PAD=16
def net_pass(q,s):
    """q: linear, schon mit Grundhelligkeit. Ergebnis im Wurzelraum."""
    e=np.sqrt(np.clip(q,0,1)); ph,pw=-e.shape[0]%16,-e.shape[1]%16; ep=np.pad(e,((0,ph),(0,pw),(0,0)),mode='reflect' if min(e.shape[:2])>16 else 'edge')
    i=np.concatenate([ep.transpose(2,0,1),np.full((1,)+ep.shape[:2],min(s*1.15,.2),np.float32)]); return run('rausch',i,('out0',))[0].transpose(1,2,0)[:e.shape[0],:e.shape[1]]
def blend(q,r,amount,color):
    e=np.sqrt(np.clip(q,0,1)); Le=e@LW; Lr=r@LW; ce=e-Le[...,None]; cr=r-Lr[...,None]; a=min(1.,amount); b=max(a,min(1.,color))
    o=np.maximum((Le+(Lr-Le)*a)[...,None]+ce+(cr-ce)*b,0)**2; return np.where(q>=1,q,o)
def tiles(lin,gain,s,progress=None):
    h,w=lin.shape[:2]; n=0; T=((h-1)//TILE+1)*((w-1)//TILE+1)
    for y in range(0,h,TILE):
        for x in range(0,w,TILE):
            y0,x0=max(0,y-PAD),max(0,x-PAD); q=lin[y0:min(h,y+TILE+PAD),x0:min(w,x+TILE+PAD)].astype(np.float32)*gain; r=net_pass(q,s); n+=1
            if progress and progress(n/T) is False: return
            sl=(slice(y-y0,y-y0+TILE),slice(x-x0,x-x0+TILE)); yield (slice(y,min(h,y+TILE)),slice(x,min(w,x+TILE))),q[sl],r[sl]
def denoise(lin,gain,amount,color,progress=None):
    """Ganzes Bild in Kacheln. None, wenn abgebrochen."""
    out=np.empty_like(lin); s=_sigma(lin,gain); done=0
    for p,q,r in tiles(lin,gain,s,progress): out[p]=blend(q,r,amount,color)/gain; done+=q.shape[0]*q.shape[1]
    return out if done==lin.shape[0]*lin.shape[1] else None
def _sigma(lin,gain):
    h,w=lin.shape[:2]; R=[]
    for y in np.linspace(0,max(0,h-130),7).astype(int):
        for x in np.linspace(0,max(0,w-130),7).astype(int):
            e=np.sqrt(np.clip(lin[y:y+128,x:x+128].astype(np.float32)*gain,0,1)); d=(e[:-1,:-1]+e[1:,1:]-e[:-1,1:]-e[1:,:-1])/2; R.append(np.median(np.abs(d),axis=(0,1)).mean()*1.48)
    R.sort(); return float(np.clip(np.mean(R[len(R)//8:len(R)//2+1]),.002,.17))
if __name__=='__main__':
    import ncnn
    i,n=_best()
    if i>=0:
        use_gpu=i+1; x=np.random.default_rng(0).random((4,256,256),np.float32); a=run('dyna',x,('out0','out2')); r=run('rausch',x[:, :64,:64]*.3+.2,('out0',))[0]
        use_gpu=False; _nets.clear(); b=run('dyna',x,('out0','out2')); r2=run('rausch',x[:, :64,:64]*.3+.2,('out0',))[0]
        if not all(np.isfinite(v).all() for v in a+[r]) or np.abs(sig(a[0])-sig(b[0])).mean()>.05 or np.abs(r-r2).mean()>.02: i=-1
    print(json.dumps(dict(gpu=i,name=n)),flush=True); os._exit(0)

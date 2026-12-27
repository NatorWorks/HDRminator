# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import cv2,numpy as np,os,labels as B
cv2.setNumThreads(1)
S=256;P=336
DROP=B.R("94 125 131 217 222 267 281 326 327 330 337 353 404 417 420 422 433 447 491 501 503 520 521 525 582 600 621 657 660 677 686 740 777 786 803 837 873 933 953 972 1012 1043 1064 1089 1101 1122 1124 1138 1142 1147 1152 1160 1161 1174 1184 1188 1189 1196 1212 1227 1246 1248 189 603")
ZERO=B.R("13 106 636 1239"); ONE={943,129}
NONEG=B.R('57 88 93 140 196 212 238 254 291 297 304 321 331 338 366 393 405 445 472 482 588 604 658 668 694 701 708 723 730 738 742 821 830 839 852 863 864 872 908 910 928 959 965 984 993 996 1001 1031 1034 1035 1044 1080 1085 1093 1100 1102 32 159 178 5 266 278 302 204 37 98 48 80 82 126 167 257 285 337 418 459 488 506 555 562 582 672 703 777 825 847 850 1023 1033 1048 1252 1255 1257 1263 1266')
N=len([f for f in os.listdir('ph') if f.endswith('.jpg')])
RT={109,129,371,485,640,410}                      # echte Milchstrassenfotos nur zum Testen
def is_test(i): return i in RT if i in B.MW else i%6==0
def load():
    if os.path.exists('cache.npz'): z=np.load('cache.npz'); return z['im'],z['sk'],z['w']
    im=np.zeros((N,P,P,3),np.uint8);sk=np.zeros((N,P,P),np.uint8);w=np.zeros(N,np.float32)
    for i in range(N):
        a=cv2.imread(f'ph/{i:04d}.jpg')[:,:,::-1]; im[i]=cv2.resize(a,(P,P),interpolation=cv2.INTER_AREA)
        if B.cls(i)==5: w[i]=0 if i in NONEG else .5
        else:
            m=cv2.imread(f'sky_t/{i:04d}.png',0); sk[i]=cv2.resize(m,(P,P),interpolation=cv2.INTER_AREA); w[i]=0 if i in DROP else 1
            if i in ZERO: sk[i]=0;w[i]=1
            if i in ONE: sk[i]=255;w[i]=1
    np.savez('cache.npz',im=im,sk=sk,w=w); return im,sk,w
l2=np.where(np.arange(256)/255<=.04045,np.arange(256)/255/12.92,((np.arange(256)/255+.055)/1.055)**2.4).astype(np.float32)
LW=np.array([.2126,.7152,.0722],np.float32)
# --- Milchstrassen-Panorama (Axel Mellinger, via Stellarium) ---
_pano=None
def pano():
    global _pano
    if _pano is None:
        a=cv2.imread('sky/stellarium-data/usr/share/stellarium/textures/milkyway.png')[:,:,2::-1].astype(np.float32)/255
        _pano=(a, cv2.GaussianBlur(a@LW,(0,0),14))
    return _pano
def gal():
    ra,de=np.radians(192.859),np.radians(27.128)
    ngp=np.array([np.cos(de)*np.cos(ra),np.cos(de)*np.sin(ra),np.sin(de)])
    ra,de=np.radians(266.405),np.radians(-28.936); gc=np.array([np.cos(de)*np.cos(ra),np.cos(de)*np.sin(ra),np.sin(de)])
    return gc,np.cross(ngp,gc),ngp
def mw_view(r,n):
    A,Bl=pano(); H,W=Bl.shape; gx,gy,gz=gal()
    l=r.normal(0,45) if r.random()<.75 else r.uniform(-180,180); b=r.normal(0,14); l,b=np.radians([l,b])
    f=gx*np.cos(b)*np.cos(l)+gy*np.cos(b)*np.sin(l)+gz*np.sin(b); f/=np.linalg.norm(f)
    u=np.cross(f,r.normal(size=3));u/=np.linalg.norm(u);v=np.cross(f,u)
    t=np.tan(np.radians(r.uniform(38,105)/2)); y,x=np.mgrid[-1:1:n*1j,-1:1:n*1j].astype(np.float32); asp=r.uniform(.62,1.5); y=y*t/np.sqrt(asp);x=x*t*np.sqrt(asp)
    d=f[None,None]+x[...,None]*u+y[...,None]*v; d/=np.linalg.norm(d,axis=2,keepdims=True)
    ra=np.arctan2(d[...,1],d[...,0]); de=np.arcsin(np.clip(d[...,2],-1,1))
    px=((.5-ra/(2*np.pi))%1*W).astype(np.float32); py=((.5-de/np.pi)*H).astype(np.float32)
    c=cv2.remap(A,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); m=cv2.remap(Bl,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    gb=np.degrees(np.arcsin(np.clip(d@gz,-1,1)))
    return c,np.clip((m-.035)/.13,0,1)*np.exp(-(gb/16)**2*.6)
def stars(r,n,dens):
    o=np.zeros((n,n,3),np.float32); k=int(dens); x=r.integers(1,n-1,k);y=r.integers(1,n-1,k); a=np.minimum((r.pareto(1.5,k)+.1)*.03,1.2)
    t=r.uniform(-1,1,k)[:,None]; c=a[:,None]*np.concatenate([1+.25*t,np.ones((k,1)),1-.25*t],1)
    np.add.at(o,(y,x),c.astype(np.float32)); return cv2.GaussianBlur(o,(0,0),r.uniform(.4,.7))*1.5
def night(r,lin,sk,mw=True):
    n=lin.shape[0]; s=sk[...,None]
    fg=lin*2**r.uniform(-6.8,-2.8); g=(fg@LW)[...,None]; fg=(g+(fg-g)*r.uniform(.15,.8))*np.array([r.uniform(.8,1.25),1,r.uniform(.85,1.4)],np.float32)
    yy=np.linspace(0,1,n,dtype=np.float32)[:,None,None]; hz=np.clip((yy-r.uniform(0,.3))*r.uniform(.8,1.6),0,1)**r.uniform(1.2,3)
    base=r.uniform(.004,.03); tint=np.array([r.uniform(.6,1.25),r.uniform(.8,1.05),r.uniform(.7,1.9)],np.float32)
    lp=np.array([[1.5,.9,.45],[1.1,1.05,.8],[.6,1.2,.6],[1.4,.7,1.0]],np.float32)[r.integers(4)]
    sky=base*tint*np.ones((n,n,1),np.float32)+hz*base*r.uniform(0,7)*lp
    m=np.zeros((n,n),np.float32)
    if mw:
        c,m=mw_view(r,n); c=c**r.uniform(1.0,1.7); gn=np.exp(r.uniform(np.log(.12),np.log(1.3))); c=c*gn; cg=(c@LW)[...,None]; c=np.maximum(cg+(c-cg)*r.uniform(.3,1.6),0)*np.array([r.uniform(.8,1.5),1,r.uniform(.7,1.2)],np.float32)
        ex=(1-.6*hz); sky=sky+c*ex; vis=np.clip(gn*.35/(base*3+.02),.0,1); m=m*np.clip(vis*1.6,0,1)*ex[...,0]
    sky=sky+stars(r,n,np.exp(r.uniform(3.5,7.3)))*r.uniform(.15,.8)
    o=(fg*(1-s)+sky*s); o*=r.uniform(.6,2.2); m=m*sk
    o=o+r.normal(0,1,o.shape).astype(np.float32)*np.sqrt(np.maximum(o,0)*r.uniform(0,.0006)+r.uniform(0,6e-7))
    return np.maximum(o,0).astype(np.float32),m
def bf(x,k): return cv2.boxFilter(x,-1,(k,k),borderType=cv2.BORDER_REFLECT)
def base(L,k=33,e=1.5):
    m=bf(L,k);v=bf(L*L,k)-m*m;a=v/(v+e);b=m-a*m;return bf(a,k)*L+bf(b,k)
def encode(x):
    Y=np.clip(x@LW,1e-5,None); k=np.clip(.18/np.exp(np.log(Y+2e-4).mean()),.02,400)
    z=x*k; z=(z/(1+z))**(1/2.2)
    return np.concatenate([(z-.45)/.23,np.full(z.shape[:2]+(1,),np.log2(k)/6,np.float32)],2).astype(np.float32)
def degrade(r,x,strong=1.):
    if r.random()<.2: return x,np.zeros(x.shape[:2],np.float32)
    L=np.log2(np.clip(x@LW,2e-3,None)).astype(np.float32); b=base(L); c=1+r.uniform(0,1.0)*strong; p=np.percentile(b,r.uniform(35,85)); g=(b-p)*(c-1)+np.clip(r.normal(0,.9),-2.2,2)*strong
    if r.random()<.3:
        yy,xx=np.mgrid[-1:1:x.shape[0]*1j,-1:1:x.shape[1]*1j]; t=r.uniform(0,2*np.pi); g=g+(xx*np.cos(t)+yy*np.sin(t))*r.uniform(0,.9)
    g=np.clip(g,-5,4).astype(np.float32); return x*2**g[...,None],-g
class DS:
    def __init__(s,n,seed=0,test=False):
        s.im,s.sk,s.w=load(); s.n=n;s.seed=seed; ids=[i for i in range(N) if is_test(i)==test]; f=lambda *c:[i for i in ids if B.cls(i) in c]
        s.g=[f(0),f(1),f(4),f(3),[i for i in ids if B.cls(i)==2],f(5)]; s.fg=[i for i in f(0,1,4) if s.w[i] and 40<s.sk[i].mean()<215 and s.sk[i][:40].mean()>150]
    def __len__(s): return s.n
    def __getitem__(s,k):
        r=np.random.default_rng(s.seed*10**6+k); t=r.choice(8,p=[.20,.10,.18,.12,.06,.11,.16,.07])
        i=int(r.choice(s.fg if t>5 else s.g[t])); a=s.im[i];m=s.sk[i].astype(np.float32)/255;w=s.w[i]
        q=int(r.uniform(.72,1)*P) if t!=4 else int(r.uniform(.6,1)*P); q2=int(np.clip(q*r.uniform(.85,1.15),200,P)); y=r.integers(0,P-q2+1);x=r.integers(0,P-q+1)
        a=cv2.resize(a[y:y+q2,x:x+q],(S,S),interpolation=cv2.INTER_AREA);m=cv2.resize(m[y:y+q2,x:x+q],(S,S),interpolation=cv2.INTER_AREA)
        if r.random()<.5: a=a[:,::-1];m=m[:,::-1]
        lin=l2[a].copy(); mw=np.zeros((S,S),np.float32); mws=1.; c=B.cls(i); pres=float(i in B.MW); gw=1.
        if c==5: w=w*.3
        if t>5 and r.random()<.22:                 # Himmel füllt (fast) das ganze Bild, höchstens Äste am Rand
            m=np.ones((S,S),np.float32)
            if r.random()<.6:
                z=cv2.GaussianBlur(r.random((S,S)).astype(np.float32),(0,0),r.uniform(2,7)); z=(z-z.mean())/z.std(); yy,xx=np.mgrid[0:1:S*1j,0:1:S*1j]; e=r.integers(4); d=[yy,1-yy,xx,1-xx][e]; m=np.where(z+(.35-d)*r.uniform(3,9)>r.uniform(.6,1.6),0,1).astype(np.float32); m=cv2.GaussianBlur(m,(0,0),.7)
        if t==6: lin,mw=night(r,lin,m,True); pres=float(np.clip(mw.mean()*14,0,1)>.5); 
        elif t==7: lin,mw=night(r,lin,m,False); pres=0.
        elif i in B.MW: mws=0.
        if t>5: c=2
        if t<=5 and r.random()<.6:
            lin=lin*np.array([r.uniform(.82,1.2),1,r.uniform(.82,1.2)],np.float32); g=(lin@LW)[...,None]; lin=np.maximum(g+(lin-g)*r.uniform(.4,1.35),0)
        if t==5 : gw=.4
        xd,g=degrade(r,lin,.45 if c in(2,3) else 1.)
        if r.random()<.5: xd=np.minimum(xd,1.)
        if r.random()<.3: xd=np.maximum(xd+r.normal(0,1,xd.shape)*np.sqrt(xd*r.uniform(0,.001)+1e-7),0)
        if r.random()<.35: xd=(np.round(np.clip(xd,0,1)**(1/2.2)*255)/255)**2.2
        d=lambda z:cv2.resize(z.astype(np.float32),(128,128),interpolation=cv2.INTER_AREA)[None]
        return encode(xd.astype(np.float32)).transpose(2,0,1),np.concatenate([d(m),d(mw),d(g)]),np.array([w if t<=5 else 1.,mws,gw],np.float32),c,np.float32(pres)

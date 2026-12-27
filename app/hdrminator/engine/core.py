# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""Verbindet Bild, KI-Karten, Regler und GPU."""
import os,numpy as np
from . import io,ai,gl,presets,params
class Doc:
    def __init__(s,img,maps): s.img=img; s.maps=maps; s.dn=None; s.dnkey=None; s.sig={}
    @property
    def info(s): return s.maps['info']
    @property
    def size(s): return s.img.size
def make_doc(img):
    img.build(); return Doc(img,ai.analyze(img))
def source_for(doc,P,progress=None):
    """Quelle für den Export: bei Bedarf das ganze Bild entrauschen. None = abgebrochen."""
    if not P['dn'] and not P['dnColor']: return doc.img
    a=ai.denoise(doc.img.lin,doc.info['gain'],P['dn']/100,P['dnColor']/100,progress)
    return None if a is None else io.Img(a,doc.img.meta,doc.img.raw,doc.img.name).build()
def plan(R,doc,view,size):
    """Passende Verkleinerungsstufe und Kachel für eine Ansicht."""
    W,H=doc.size; need=size[0]/max(1e-9,(view[2]-view[0])*W); lv=0; M=doc.img.mips
    while lv+1<len(M) and M[lv+1].shape[1]/W>=need*.999: lv+=1
    h,w=M[lv].shape[:2]; m=R.MARGIN
    return lv,(max(0,int(view[0]*w)-m),max(0,int(view[1]*h)-m),min(w,int(np.ceil(view[2]*w))+m),min(h,int(np.ceil(view[3]*h))+m))
def dn_tile(doc,lv,b,compute=True):
    """KI-entrauschte Kachel aus dem Zwischenspeicher oder neu berechnet."""
    k=(lv,)+b
    if doc.dnkey==k: return doc.dn
    if not compute: return None
    a=doc.img.mips[lv]; g=doc.info['gain']
    if lv not in doc.sig: doc.sig[lv]=ai._sigma(a,g)
    t=a[b[1]:b[3],b[0]:b[2]]; r=np.empty(t.shape,np.float32)
    for p,q,x in ai.tiles(t,g,doc.sig[lv]): r[p]=x
    doc.dn=r; doc.dnkey=k; return r
def render_view(R,doc,view,size,P,plain=False,mask=0,dn=True):
    """view: Ausschnitt 0..1 im Gesamtbild, size: Pixelgröße der Ausgabe. dn: Entrauschen notfalls berechnen."""
    if R.cur is not doc: R.set_maps(doc.maps); R.cur=doc
    W,H=doc.size; lv,b=plan(R,doc,view,size); a=doc.img.mips[lv]; h,w=a.shape[:2]; x0,y0,x1,y1=b; t=a[y0:y1,x0:x1]; key=(id(a),)+b; n=(P['dn'],P['dnColor'])
    if not plain and n!=(0,0):
        r=dn_tile(doc,lv,b,dn)
        if r is not None: g=doc.info['gain']; t=ai.blend(t.astype(np.float32)*g,r,n[0]/100,n[1]/100)/g; key+=n
    lut=presets.get_lut(P['lut']) if P['lut'] and not plain else None
    return R.render(t,key,(x0/w,y0/h,x1/w,y1/h),view,size,w/W,P,lut,plain,8,mask,W/H)
def export(R,doc,P,scale=1.,bits=8,progress=None,src=None):
    """Volle Auflösung in Kacheln, daher auch für Karten mit wenig Speicher."""
    src=src or source_for(doc,P)
    if R.cur is not doc: R.set_maps(doc.maps); R.cur=doc
    W,H=doc.size; w,h=max(1,round(W*scale)),max(1,round(H*scale)); lut=presets.get_lut(P['lut']) if P['lut'] else None; T=min(1536,R.maxtex-64)
    lv=0
    while lv+1<len(src.mips) and src.mips[lv+1].shape[1]>=w*.999: lv+=1
    a=src.mips[lv]; ah,aw=a.shape[:2]; out=np.empty((h,w,3),np.uint8 if bits==8 else np.float32); m=R.MARGIN; n=0; N=((h-1)//T+1)*((w-1)//T+1)
    for y in range(0,h,T):
        for x in range(0,w,T):
            tw,th=min(T,w-x),min(T,h-y); v=(x/w,y/h,(x+tw)/w,(y+th)/h); x0,x1=max(0,int(v[0]*aw)-m),min(aw,int(np.ceil(v[2]*aw))+m); y0,y1=max(0,int(v[1]*ah)-m),min(ah,int(np.ceil(v[3]*ah))+m)
            out[y:y+th,x:x+tw]=R.render(a[y0:y1,x0:x1],None,(x0/aw,y0/ah,x1/aw,y1/ah),v,(tw,th),aw/W,P,lut,False,bits,0,W/H); n+=1
            if progress and progress(n/N) is False: return None
    return out

# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""Eingebaute Looks und .cube-Leser."""
import os,sys,json,numpy as np
from . import params as PR
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def cfg():
    d=os.path.join((os.environ.get('APPDATA') if sys.platform=='win32' else os.environ.get('XDG_CONFIG_HOME')) or os.path.expanduser('~/.config'),'hdrminator')
    if not os.path.isdir(d):                    # Einstellungen, Looks und LUTs aus der Zeit als Dynaminator übernehmen
        a=os.path.join(os.path.dirname(d),'dynaminator')
        if os.path.isdir(a):
            import shutil
            try: shutil.copytree(a,d)
            except OSError: pass
    os.makedirs(d,exist_ok=True); return d
def userdir(n):
    d=os.path.join(cfg(),n); os.makedirs(d,exist_ok=True); return d
class CubeError(ValueError): pass
def parse_cube(path):
    """Liest 1D- und 3D-LUTs. Ergebnis: (Tabelle [b][g][r][3], Untergrenze, Obergrenze)."""
    if os.path.getsize(path)>120_000_000: raise CubeError('Datei ist zu groß')
    n3=n1=0; lo=[0.,0.,0.];hi=[1.,1.,1.]; data=[]
    with open(path,encoding='utf-8-sig',errors='replace') as f:
        for z in f:
            z=z.split('#')[0].strip()
            if not z: continue
            c=z[0]
            if c.isdigit() or c in '-+.':
                v=z.replace(',',' ').split()
                if len(v)<3: raise CubeError('Fehlerhafte Zeile: '+z[:40])
                data.append((float(v[0]),float(v[1]),float(v[2]))); continue
            k=z.split(); u=k[0].upper()
            try:
                if u=='LUT_3D_SIZE': n3=int(k[1])
                elif u=='LUT_1D_SIZE': n1=int(k[1])
                elif u=='DOMAIN_MIN': lo=[float(x) for x in k[1:4]]
                elif u=='DOMAIN_MAX': hi=[float(x) for x in k[1:4]]
                elif u in('LUT_3D_INPUT_RANGE','LUT_1D_INPUT_RANGE'): lo=[float(k[1])]*3; hi=[float(k[2])]*3
            except (ValueError,IndexError): raise CubeError('Fehlerhafte Zeile: '+z[:40])
    a=np.array(data,np.float32)
    if n3 and not 2<=n3<=129 or n1 and not 2<=n1<=65536: raise CubeError('Ungültige LUT-Größe')
    if len(lo)<3 or len(hi)<3 or any(h-l<1e-6 for l,h in zip(lo,hi)) or not np.isfinite(a).all(): raise CubeError('Ungültige Werte')
    if n1 and n3 and len(a)==n1+n3**3:                      # Resolve: 1D-Vorstufe plus 3D
        s,b=a[:n1],a[n1:]; g=np.linspace(0,1,65); x=np.clip(np.stack([np.interp(g,np.linspace(0,1,n1),s[:,c]) for c in range(3)],1),0,1); t=_apply(b.reshape(n3,n3,n3,3),x); 
        return np.clip(t,0,1).astype(np.float32),tuple(lo),tuple(hi)
    if n3:
        if len(a)!=n3**3: raise CubeError(f'Erwartet {n3**3} Einträge, gefunden {len(a)}')
        return np.clip(a.reshape(n3,n3,n3,3),0,1),tuple(lo),tuple(hi)
    if n1:
        if len(a)!=n1: raise CubeError(f'Erwartet {n1} Einträge, gefunden {len(a)}')
        g=np.linspace(0,1,65); c=[np.interp(g,np.linspace(0,1,n1),a[:,k]) for k in range(3)]; b,gg,r=np.meshgrid(c[2],c[1],c[0],indexing='ij'); return np.clip(np.stack([r,gg,b],3),0,1).astype(np.float32),tuple(lo),tuple(hi)
    raise CubeError('Keine LUT-Größe angegeben (LUT_3D_SIZE)')
def _apply(t,x):
    n=t.shape[0]; b,g,r=np.meshgrid(x[:,2],x[:,1],x[:,0],indexing='ij'); p=[v*(n-1) for v in(b,g,r)]; i=[np.minimum(v.astype(int),n-2) for v in p]; f=[v-k for v,k in zip(p,i)]; o=0
    for c in range(8):
        d=[(c>>k)&1 for k in range(3)]; w=1
        for k in range(3): w=w*(f[k] if d[k] else 1-f[k])
        o=o+w[...,None]*t[i[0]+d[0],i[1]+d[1],i[2]+d[2]]
    return o
_cache={}
def luts():
    """{Kennung: Pfad}; 'b:' = mitgeliefert, 'u:' = vom Benutzer."""
    o={}
    for pre,d in(('b:',os.path.join(HERE,'data','luts')),('u:',userdir('luts'))):
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.lower().endswith('.cube'): o[pre+f[:-5]]=os.path.join(d,f)
    return o
def get_lut(k):
    if not k: return None
    if k in _cache: return _cache[k]
    p=luts().get(k)
    if not p: return None
    try: t=parse_cube(p)
    except Exception: return None
    if len(_cache)>40: _cache.clear()
    _cache[k]=t; return t
# --- Looks: (Kategorie, Name de, Name en, Werte) ---
def _h(**k):
    N={'rot':0,'orange':1,'gelb':2,'gruen':3,'tuerkis':4,'blau':5,'violett':6,'magenta':7}; return {f'hsl{N[a]*3+j}':x for a,v in k.items() for j,x in enumerate(v) if x}
CATS=[('auto','KI-Automatik','AI auto'),('real','Realistisch','Realistic'),('land','Landschaft','Landscape'),('sun','Sonnenauf- und -untergang','Sunrise & sunset'),('mw','Milchstraße','Milky Way'),('city','Stadt und Nacht','City & night'),('arch','Architektur','Architecture'),('drama','Dramatisch','Dramatic'),('art','Künstlerisch','Artistic'),('bw','Schwarzweiß','Black & white')]
B=[
('real','Natürlich','Natural',dict(ai=60,smartstruct=20,vibrance=12)),
('real','Natürlich kräftig','Natural vivid',dict(ai=75,smartstruct=35,vibrance=25,contrast=8,colorcontrast=12)),
('real','Klar','Clear',dict(ai=65,smartstruct=30,clarity=15,dehaze=25,vibrance=12)),
('real','Sanftes HDR','Soft HDR',dict(ai=90,hdr=25,smartstruct=15,vibrance=10,radiance=12)),
('real','Ausgewogenes HDR','Balanced HDR',dict(ai=90,hdr=35,smartstruct=45,clarity=15,vibrance=18,contrast=8)),
('real','Details betont','Detailed',dict(ai=70,smartstruct=70,detailM=20,detailS=15,vibrance=8)),
('land','Alpenpanorama','Alpine panorama',dict(ai=75,hdr=15,smartstruct=50,dehaze=30,polar=30,vibrance=20,skyDrama=20)),
('land','Sattes Grün','Lush green',dict(ai=75,smartstruct=35,vibrance=18,**_h(gruen=(5,22,4),gelb=(12,8,0)),skyDrama=10)),
('land','Herbstwald','Autumn forest',dict(ai=75,smartstruct=40,vibrance=15,temp=8,**_h(orange=(0,25,5),gelb=(-14,20,0),rot=(4,15,0),gruen=(-20,-10,0)))),
('land','Wasser und Himmel','Water & sky',dict(ai=70,smartstruct=30,polar=45,vibrance=15,skyDrama=25,**_h(blau=(-4,12,-4),tuerkis=(0,18,0)))),
('land','Nebelmorgen','Misty morning',dict(ai=55,dehaze=-25,contrast=-6,temp=-6,vibrance=5,radiance=25,warmglow=20)),
('land','Winterlicht','Winter light',dict(ai=65,smartstruct=35,temp=-10,whites=8,vibrance=10,clarity=10)),
('land','Weite Klarheit','Crystal vista',dict(ai=70,smartstruct=40,dehaze=45,clarity=20,vibrance=15,skyDrama=15)),
('sun','Goldene Stunde','Golden hour',dict(ai=75,smartstruct=20,temp=16,vibrance=18,radiance=30,warmglow=60)),
('sun','Glühender Himmel','Glowing sky',dict(ai=85,hdr=15,smartstruct=25,skySat=25,skyDrama=35,vibrance=15,**_h(orange=(-3,18,0),rot=(3,12,0)))),
('sun','Purpurabend','Purple dusk',dict(ai=75,tShHue=265,tShSat=28,tHiHue=25,tHiSat=25,vibrance=18,skyDrama=15)),
('sun','Sanftes Morgenrot','Soft dawn',dict(ai=70,contrast=-8,radiance=35,warmglow=50,vibrance=12,tHiHue=15,tHiSat=15)),
('sun','Gegenlicht retten','Backlight rescue',dict(ai=115,hdr=25,highlights=-35,shadows=30,smartstruct=20,vibrance=12)),
('mw','Milchstraße natürlich','Milky Way natural',dict(mw=True,ai=30,mwBand=22,mwContrast=35,mwColor=22,mwLp=45,mwDark=12,mwStars=10,mwStarCol=15,mwFg=25,mwNat=85,dn=35,dnColor=40,vibrance=5)),
('mw','Milchstraße klar','Milky Way clear',dict(mw=True,ai=35,mwBand=32,mwContrast=60,mwColor=35,mwLp=65,mwDark=25,mwStars=22,mwStarCol=22,mwFg=32,mwNat=70,dn=40,dnColor=50,vibrance=6)),
('mw','Galaktisches Zentrum','Galactic core',dict(mw=True,ai=30,mwBand=45,mwContrast=80,mwColor=50,mwLp=70,mwDark=32,mwStars=35,mwStarCol=30,mwFg=25,mwNat=55,dn=45,dnColor=55,vibrance=8)),
('mw','Milchstraße kühl','Milky Way cool',dict(mw=True,ai=30,mwBand=28,mwContrast=45,mwColor=22,mwLp=60,mwDark=20,mwStars=18,mwFg=25,mwNat=80,temp=-14,dn=40,dnColor=50)),
('mw','Milchstraße warm','Milky Way warm',dict(mw=True,ai=30,mwBand=28,mwContrast=45,mwColor=30,mwLp=35,mwDark=15,mwStars=15,mwFg=28,mwNat=80,temp=10,dn=40,dnColor=45)),
('mw','Landschaft unter Sternen','Landscape under stars',dict(mw=True,ai=35,mwBand=22,mwContrast=35,mwColor=20,mwLp=45,mwDark=8,mwStars=10,mwFg=60,mwNat=82,fgStruct=20,dn=50,dnColor=55)),
('city','Blaue Stunde','Blue hour',dict(ai=70,smartstruct=30,temp=-12,vibrance=22,highlights=-25,**_h(blau=(0,12,0),orange=(0,10,0)))),
('city','Stadtlichter','City lights',dict(ai=65,hdr=15,smartstruct=35,highlights=-35,vibrance=20,radiance=20,warmglow=45,dn=20)),
('city','Neon','Neon',dict(ai=55,smartstruct=30,vibrance=35,contrast=15,tShHue=225,tShSat=25,**_h(magenta=(0,25,5),violett=(5,20,0),tuerkis=(0,20,0)))),
('city','Regennacht','Rainy night',dict(ai=60,smartstruct=35,clarity=20,temp=-8,saturation=-10,tShHue=200,tShSat=18,radiance=18)),
('arch','Fassade','Facade',dict(ai=70,smartstruct=55,clarity=15,detailS=15,vibrance=10,sharpen=20)),
('arch','Innenraum','Interior',dict(ai=110,hdr=30,smartstruct=25,highlights=-30,temp=-6,vibrance=10)),
('arch','Alte Mauern','Old walls',dict(ai=75,smartstruct=70,detailM=20,vibrance=5,temp=6,clarity=15)),
('arch','Kirchenlicht','Cathedral light',dict(ai=100,hdr=30,smartstruct=35,highlights=-25,radiance=25,warmglow=40,temp=4)),
('drama','Gewitterstimmung','Stormy',dict(ai=70,hdr=20,smartstruct=60,clarity=35,skyDrama=70,skyEv=-25,saturation=-12,contrast=12,temp=-5)),
('drama','Klassischer HDR-Look','Classic HDR look',dict(ai=110,hdr=75,smartstruct=125,clarity=65,detailM=45,vibrance=30,contrast=12)),
('drama','Extremes HDR','Extreme HDR',dict(ai=130,hdr=100,smartstruct=150,clarity=100,detailM=75,detailL=55,micro=30,vibrance=40,contrast=15)),
('drama','Düster','Gloomy',dict(ai=50,hdr=20,smartstruct=55,clarity=30,exposure=-50,saturation=-30,skyDrama=50,vig=-35,tShHue=210,tShSat=20)),
('drama','Epischer Himmel','Epic sky',dict(ai=80,hdr=15,smartstruct=40,skyDrama=85,skyEv=-15,polar=35,vibrance=18)),
('art','Traumwelt','Dreamscape',dict(ai=75,radiance=65,warmglow=40,soften=30,vibrance=20,contrast=-5)),
('art','Kino Türkis-Orange','Cinematic teal-orange',dict(ai=65,smartstruct=30,contrast=12,tShHue=195,tShSat=35,tHiHue=35,tHiSat=28,saturation=-6)),
('art','Verblichen','Faded',dict(ai=55,contrast=-12,saturation=-22,curve=[[0,.07],[.25,.25],[.75,.77],[1,.95]],grain=20)),
('art','Bleach Bypass','Bleach bypass',dict(ai=65,smartstruct=45,saturation=-45,contrast=30,clarity=20)),
('art','Märchenwald','Fairy-tale forest',dict(ai=75,radiance=45,warmglow=55,smartstruct=20,**_h(gruen=(10,12,4),gelb=(6,10,4)),tShHue=190,tShSat=18)),
('bw','Schwarzweiß klar','B&W clean',dict(ai=70,saturation=-100,smartstruct=45,contrast=15,clarity=12)),
('bw','Schwarzweiß dramatisch','B&W dramatic',dict(ai=75,hdr=20,saturation=-100,smartstruct=75,clarity=40,skyDrama=70,skyEv=-40,contrast=25,vig=-20)),
('bw','Schwarzweiß Film','B&W film',dict(ai=60,saturation=-100,smartstruct=25,contrast=18,grain=35,curve=[[0,.03],[.3,.25],[.7,.76],[1,.98]])),
('bw','Schwarzweiß High Key','B&W high key',dict(ai=90,saturation=-100,smartstruct=20,exposure=45,contrast=-5,radiance=25)),
('bw','Sepia','Sepia',dict(ai=65,saturation=-100,smartstruct=30,contrast=10,tShHue=35,tShSat=30,tHiHue=40,tHiSat=30)),
]
def auto(info):
    """Startwerte passend zur erkannten Szene. Bewusst zurückhaltend."""
    c=info['cls']; d=PR.defaults(); n=info.get('noise_amt',0.); 
    if info['mw']: d.update(B[[b[1] for b in B].index('Milchstraße natürlich')][3]); return d
    d.update({'landschaft':dict(ai=75,smartstruct=35,dehaze=round(25*info.get('haze_amt',0)),vibrance=18,skyDrama=12,contrast=4),'sonnenuntergang':dict(ai=75,smartstruct=22,vibrance=16,skyDrama=18,highlights=-10),
     'sternenhimmel':dict(ai=30,smartstruct=8,dn=35,dnColor=45,vibrance=8),'nacht':dict(ai=55,smartstruct=20,highlights=-20,vibrance=12),'architektur':dict(ai=75,smartstruct=40,clarity=8,vibrance=12),'motiv':dict(ai=60,smartstruct=20,vibrance=10)}[c])
    if n>.25 and not d['dn']: d['dn']=round(min(60,20+n*50)); d['dnColor']=d['dn']
    return d
def merge_preset(cur,vals):
    """Ein Look ersetzt alle Regler; eine gewählte LUT aus dem Look zählt mit."""
    d=PR.defaults(); d.update(vals); return PR.clean(d)
def user_presets():
    o=[]; d=userdir('presets')
    for f in sorted(os.listdir(d)):
        if f.endswith(('.hdrlook','.dynlook')):
            try:
                j=json.load(open(os.path.join(d,f),encoding='utf8')); o.append((str(j.get('name') or f[:-8]),PR.clean(j.get('werte')),os.path.join(d,f)))
            except Exception: pass
    return o

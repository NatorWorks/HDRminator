# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""Laden und Speichern. Intern: lineares sRGB als float16."""
import logging,os,io as _io,struct,math,datetime,numpy as np,cv2
RAW={'.3fr','.ari','.arw','.bay','.braw','.crw','.cr2','.cr3','.cap','.data','.dcs','.dcr','.dng','.drf','.eip','.erf','.fff','.gpr','.iiq','.k25','.kdc','.mdc','.mef','.mos','.mrw','.nef','.nrw','.orf','.pef','.ptx','.pxn','.r3d','.raf','.raw','.rwl','.rw2','.rwz','.sr2','.srf','.srw','.x3f'}
STD={'.jpg','.jpeg','.jpe','.png','.tif','.tiff'}
ALL=RAW|STD
class LoadError(Exception): pass
for _n in('exifread','tifffile'): logging.getLogger(_n).setLevel(logging.CRITICAL)
_T=None
def srgb2lin(a):
    global _T
    if a.dtype==np.uint8:
        t=_curve(np.arange(256)/255); return t[a]
    if a.dtype==np.uint16:
        if _T is None: _T=_curve(np.arange(65536)/65535)
        return _T[a]
    return _curve(a)
def _curve(x):
    x=np.asarray(x,np.float32); return np.where(x<=.04045,x/12.92,((np.maximum(x,0)+.055)/1.055)**2.4).astype(np.float32)
def lin2srgb(x):
    x=np.maximum(x,0); return np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)
class Img:
    """Quellbild mit Verkleinerungsstufen."""
    def __init__(s,lin,meta=None,raw=False,name=''):
        s.lin=lin; s.meta=meta or {}; s.raw=raw; s.name=name; s.mips=None
    @property
    def size(s): return s.lin.shape[1],s.lin.shape[0]
    def build(s):
        s.mips=[s.lin]; a=s.lin
        while max(a.shape[:2])>1400:
            h,w=a.shape[0]//2,a.shape[1]//2; o=np.empty((h,w,3),np.float16)
            for y in range(0,h,512):
                n=min(512,h-y); o[y:y+n]=cv2.resize(a[2*y:2*(y+n),:2*w].astype(np.float32),(w,n),interpolation=cv2.INTER_AREA)
            s.mips.append(o); a=o
        return s
    def proxy(s,n=1024):
        a=s.mips[-1] if s.mips else s.lin; h,w=a.shape[:2]; k=min(1.,n/max(h,w))
        return cv2.resize(a.astype(np.float32),(max(8,round(w*k)),max(8,round(h*k))),interpolation=cv2.INTER_AREA)
def _frac(v):
    try:
        if hasattr(v,'num') and hasattr(v,'den'): return float(v.num)/float(v.den) if v.den else None
        return float(v)
    except Exception: return None
def read_meta(path):
    """Aufnahmedaten für Belichtungsreihen und für den Export."""
    m={}
    try:
        import exifread
        with open(path,'rb') as f: t=exifread.process_file(f,details=False)
        g=lambda *k: next((t[x] for x in k if x in t),None)
        def num(*k):
            v=g(*k)
            try: return _frac(v.values[0]) if v is not None else None
            except Exception: return None
        m['exp']=num('EXIF ExposureTime','Image ExposureTime'); m['f']=num('EXIF FNumber','Image FNumber'); m['iso']=num('EXIF ISOSpeedRatings','Image ISOSpeedRatings','EXIF PhotographicSensitivity'); m['focal']=num('EXIF FocalLength','Image FocalLength'); m['bias']=num('EXIF ExposureBiasValue')
        for a,k in(('make','Image Make'),('model','Image Model'),('date','EXIF DateTimeOriginal'),('lens','EXIF LensModel'),('artist','Image Artist'),('copyright','Image Copyright')):
            v=g(k)
            if v is not None and str(v).strip(): m[a]=str(v).strip()
        o=num('Image Orientation'); m['orient']=int(o) if o else 1
    except Exception: pass
    return {k:v for k,v in m.items() if v is not None}
def ev100(m):
    """Lichtmenge der Aufnahme in Blendenstufen (relativ), None wenn unbekannt."""
    if not m.get('exp'): return None
    return math.log2(m['exp']*(m.get('iso') or 100)/100/((m.get('f') or 1)**2))
def orient(a,o):
    return {1:lambda x:x,2:lambda x:x[:,::-1],3:lambda x:x[::-1,::-1],4:lambda x:x[::-1],5:lambda x:x.transpose(1,0,2),6:lambda x:x.transpose(1,0,2)[:,::-1],7:lambda x:x.transpose(1,0,2)[::-1,::-1],8:lambda x:x.transpose(1,0,2)[::-1]}.get(o,lambda x:x)(a)
def _icc(prof):
    """Matrixprofil lesen: (Tonkurven, Matrix nach linearem sRGB) oder None."""
    try:
        n=struct.unpack('>I',prof[128:132])[0]; T={}
        for i in range(n):
            s,o,l=struct.unpack('>4sII',prof[132+12*i:144+12*i]); T[s]=prof[o:o+l]
        xyz=lambda b:np.array(struct.unpack('>3i',b[8:20]))/65536
        M=np.stack([xyz(T[b'rXYZ']),xyz(T[b'gXYZ']),xyz(T[b'bXYZ'])],1)
        def trc(b):
            if b[:4]==b'curv':
                c=struct.unpack('>I',b[8:12])[0]
                if c==0: return lambda x:x
                v=np.frombuffer(b[12:12+2*c],'>u2').astype(np.float64)
                if c==1: return lambda x,g=v[0]/256:x**g
                return lambda x:np.interp(x,np.linspace(0,1,c),v/65535)
            if b[:4]==b'para':
                f=struct.unpack('>H',b[8:10])[0]; k=[1,3,4,5,7][f]; p=[v/65536 for v in struct.unpack(f'>{k}i',b[12:12+4*k])]
                g=p[0];a,bb=(p[1],p[2]) if k>1 else (1,0)
                if f==0: return lambda x:x**g
                if f in(1,2): c=p[3] if f==2 else 0; return lambda x:np.where(x>=-bb/a,np.maximum(a*x+bb,0)**g+c,c)
                c,d=p[3],p[4]; e,ff=(p[5],p[6]) if f==4 else (0,0); return lambda x:np.where(x>=d,np.maximum(a*x+bb,0)**g+e,c*x+ff)
            return None
        t=[trc(T[k]) for k in(b'rTRC',b'gTRC',b'bTRC')]
        if None in t: return None
        S=np.array([[.4360747,.3850649,.1430804],[.2225045,.7168786,.0606169],[.0139322,.0971045,.7141733]]); return t,np.linalg.inv(S)@M
    except Exception: return None
def to_linear(a,prof=None):
    """RGB uint8/uint16/float -> float16 linear sRGB, Farbprofil berücksichtigt."""
    q=_icc(prof) if prof else None; out=np.empty(a.shape,np.float16); luts=None; same=True
    if q:
        n={np.dtype('u1'):256,np.dtype('u2'):65536}.get(a.dtype); x=np.linspace(0,1,n or 65536); luts=[f(x).astype(np.float32) for f in q[0]]; M=q[1].astype(np.float32)
        same=np.abs(M-np.eye(3)).max()<.012 and np.abs(luts[1]-_curve(x)).max()<.006
    for y in range(0,a.shape[0],512):
        b=a[y:y+512]
        if same: r=srgb2lin(b)
        else:
            i=b if n else (np.clip(b,0,1)*65535).astype(np.uint16); r=np.maximum(np.stack([luts[c][i[...,c]] for c in range(3)],2)@M.T,0)
        out[y:y+512]=r
    return out
def load(path,half=False):
    ext=os.path.splitext(path)[1].lower(); meta=read_meta(path)
    if not os.path.isfile(path): raise LoadError('Datei nicht gefunden')
    if ext in RAW:
        try: return _raw(path,meta,half)
        except LoadError: raise
        except Exception as e:
            if ext!='.dng': raise LoadError('Diese Datei ist beschädigt oder kein unterstütztes RAW-Format: '+os.path.basename(path))
    if ext in('.tif','.tiff','.dng'):
        r=_tif(path,meta)
        if r: return r
    from PIL import Image,ImageOps
    Image.MAX_IMAGE_PIXELS=None
    try:
        with Image.open(path) as im:
            prof=im.info.get('icc_profile'); mode=im.mode
            try:
                x=im.getexif(); meta['exif']=x.tobytes() if len(x) else None
            except Exception: pass
            if ext=='.png' and (mode.startswith('I') or _png16(path)):
                a=cv2.imdecode(np.fromfile(path,np.uint8),cv2.IMREAD_UNCHANGED)
                if a is not None and a.dtype==np.uint16: return Img(to_linear(_rgb(a),prof),meta,name=path)
            if mode in('CMYK','LAB'):
                from PIL import ImageCms
                try: im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(_io.BytesIO(prof)),ImageCms.createProfile('sRGB'),outputMode='RGB') if prof else im.convert('RGB')
                except Exception: im=im.convert('RGB')
                prof=None
            im=ImageOps.exif_transpose(im)
            if im.mode in('RGBA','LA','P'):
                im=im.convert('RGBA'); bg=Image.new('RGBA',im.size,(0,0,0,255)); bg.alpha_composite(im); im=bg
            if im.mode=='L': prof=None
            a=np.asarray(im.convert('RGB'))
    except Exception as e: raise LoadError(f'Bild konnte nicht gelesen werden ({e})')
    return Img(to_linear(a,prof),meta,name=path)
def _png16(p):
    with open(p,'rb') as f: h=f.read(26)
    return len(h)==26 and h[24]==16
def _rgb(a):
    if a.ndim==2: return np.repeat(a[...,None],3,2)
    if a.shape[2]==2: return np.repeat(a[...,:1],3,2)
    return a[...,[2,1,0]]
def _tif(path,meta):
    prof=None
    try:
        import tifffile
        with tifffile.TiffFile(path) as t:
            pg=t.pages[0]; v=pg.tags.get(34675); prof=bytes(v.value) if v else None; spp=pg.samplesperpixel; ph=int(pg.photometric); meta['orient']=int(pg.tags[274].value) if 274 in pg.tags else 1; isf=pg.dtype is not None and pg.dtype.kind=='f'
        if ph not in(1,2): return None
        a=None
        try: a=tifffile.imread(path,key=0)
        except Exception: pass
        if a is not None:
            if a.ndim==3 and a.shape[0] in(3,4) and a.shape[2]>4: a=np.moveaxis(a,0,-1)
            if a.ndim==2 or a.shape[2]<3: a=np.repeat(a[...,None] if a.ndim==2 else a[...,:1],3,2); prof=None
            a=a[...,:3]
        else:
            a=cv2.imdecode(np.fromfile(path,np.uint8),cv2.IMREAD_UNCHANGED|cv2.IMREAD_IGNORE_ORIENTATION)
            if a is None: return None
            a=_rgb(a)
        if a.dtype.kind=='f':
            a=np.nan_to_num(a.astype(np.float32),posinf=6e4,neginf=0); return Img(orient(np.clip(a,0,6e4).astype(np.float16),meta['orient']).copy(),meta,raw=float(np.percentile(a[::8,::8],99.9))>1.2,name=path)
        if a.dtype not in(np.uint8,np.uint16): return None
        return Img(orient(to_linear(a,prof),meta['orient']).copy(),meta,name=path)
    except Exception: return None
def _raw(path,meta,half):
    import rawpy
    with open(path,'rb') as f, rawpy.imread(f) as r:
        kw=dict(output_color=rawpy.ColorSpace.sRGB,gamma=(1,1),no_auto_bright=True,use_camera_wb=True,output_bps=16,half_size=half,user_flip=None)
        try: a=r.postprocess(highlight_mode=rawpy.HighlightMode.Blend,**kw)
        except rawpy.LibRawDataError: raise LoadError('Die Datei ist beschädigt')
        except Exception: a=r.postprocess(**kw)
        if a.ndim==2 or a.shape[2]==1: a=np.repeat(a.reshape(a.shape[0],a.shape[1],1),3,2)
        try: meta['camera_wb']=[float(v) for v in r.camera_whitebalance]
        except Exception: pass
    out=np.empty(a.shape,np.float16)
    for y in range(0,a.shape[0],512): out[y:y+512]=a[y:y+512].astype(np.float32)/65535
    meta['orient']=1; own=meta.get('make') in('HDRminator','Dynaminator')
    return Img(out,meta,raw=not own,name=path)
# ---------- Speichern ----------
def srgb_icc():
    from PIL import ImageCms
    return ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
def _exif(meta):
    from PIL import Image,TiffImagePlugin as TI
    e=Image.Exif()
    if meta.get('exif'):
        try: e.load(meta['exif'])
        except Exception: e=Image.Exif()
    R=lambda v:TI.IFDRational(*__import__('fractions').Fraction(float(v)).limit_denominator(100000).as_integer_ratio())
    e[0x0131]='HDRminator'
    if 0x0112 in e: e[0x0112]=1
    for k,t in(('make',0x010f),('model',0x0110),('artist',0x013b),('copyright',0x8298)):
        if meta.get(k) and t not in e: e[t]=meta[k]
    s=e.get_ifd(0x8769)
    def put(t,v):
        if t not in s: s[t]=v
    if meta.get('exp'): put(0x829a,R(meta['exp']))
    if meta.get('f'): put(0x829d,R(meta['f']))
    if meta.get('iso'): put(0x8827,int(meta['iso']))
    if meta.get('focal'): put(0x920a,R(meta['focal']))
    if meta.get('date'): put(0x9003,meta['date'])
    if meta.get('lens'): put(0xa434,meta['lens'])
    for t in(0xa002,0xa003,0x927c): s.pop(t,None)
    return e
def save(path,fmt,a,meta=None,quality=95):
    """a: float32 0..1 sRGB-kodiert (16 Bit) oder uint8. fmt: jpg png8 png16 tif8 tif16 dng"""
    meta=meta or {}; tmp=path+'.teil'
    try:
        if fmt in('jpg','png8'):
            from PIL import Image
            u=a if a.dtype==np.uint8 else (np.clip(a,0,1)*255+.5).astype(np.uint8); im=Image.fromarray(u)
            kw=dict(icc_profile=srgb_icc())
            try: kw['exif']=_exif(meta).tobytes()
            except Exception: pass
            def wr(k):
                if fmt=='jpg': im.save(tmp,'JPEG',quality=int(quality),subsampling=0 if quality>=90 else 2,optimize=max(im.size)<9000,**k)
                else: im.save(tmp,'PNG',compress_level=4,**k)
            try: wr(kw)
            except Exception: kw.pop('exif',None); wr(kw)
        elif fmt=='png16':
            u=(np.clip(a,0,1)*65535+.5).astype(np.uint16); ok,b=cv2.imencode('.png',u[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,3])
            if not ok: raise OSError('PNG')
            import zlib
            b=b.tobytes(); d=b'sRGB\0\0'+zlib.compress(srgb_icc()); ch=struct.pack('>I',len(d))+b'iCCP'+d+struct.pack('>I',zlib.crc32(b'iCCP'+d))
            with open(tmp,'wb') as f: f.write(b[:33]); f.write(ch); f.write(b[33:])
        elif fmt in('tif8','tif16'):
            import tifffile
            u=(np.clip(a,0,1)*(65535 if fmt=='tif16' else 255)+.5).astype(np.uint16 if fmt=='tif16' else np.uint8) if a.dtype!=np.uint8 else a
            ex=[(271,2,0,meta['make'],True)] if meta.get('make') else []
            if meta.get('model'): ex.append((272,2,0,meta['model'],True))
            tifffile.imwrite(tmp,u,photometric='rgb',compression='zlib',predictor=True,software='HDRminator',iccprofile=srgb_icc(),extratags=[(t,d,c,_ascii(v),w) for t,d,c,v,w in ex],metadata=None,resolution=(300,300),resolutionunit='INCH')
        elif fmt=='dng': _dng(tmp,a,meta)
        else: raise ValueError(fmt)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
def _ascii(s): return str(s).encode('ascii','replace').decode()
def _dng(path,a,meta):
    """Lineares 16-Bit-DNG (LinearRaw) mit fertig entwickeltem Bild und neutraler Kurve."""
    import tifffile
    u=np.empty(a.shape,np.uint16)
    for y in range(0,a.shape[0],512):
        b=a[y:y+512]; b=b.astype(np.float32)/255 if b.dtype==np.uint8 else b; u[y:y+512]=(np.clip(srgb2lin(b.astype(np.float32)),0,1)*65535+.5).astype(np.uint16)
    M=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]]); I=np.linalg.inv(M)
    F=np.array([[.4360747,.3850649,.1430804],[.2225045,.7168786,.0606169],[.0139322,.0971045,.8251*.7141733/.8251]])
    q=lambda m:[int(v) for x in np.asarray(m).ravel() for v in(round(x*1000000),1000000)]
    x=[(271,2,0,'HDRminator',True),(272,2,0,'HDRminator HDR',True),(50706,1,4,(1,4,0,0),True),(50707,1,4,(1,1,0,0),True),(50708,2,0,'HDRminator HDR',True),
       (50714,3,3,(0,0,0),True),(50717,4,3,(65535,65535,65535),True),(50721,10,9,q(I),True),(50778,3,1,21,True),(50964,10,9,q(F),True),(50728,5,3,(1,1)*3,True),(50730,10,1,(0,1),True),
       (50936,2,0,'HDRminator neutral',True),(50940,11,4,(0.,0.,1.,1.),True),(51110,4,1,1,True),(274,3,1,1,True)]
    if meta.get('date'): x.append((306,2,0,_ascii(meta['date']),True))
    if meta.get('artist'): x.append((315,2,0,_ascii(meta['artist']),True))
    tifffile.imwrite(path,u,photometric=34892,planarconfig='contig',compression=None,software='HDRminator',extratags=x,metadata=None,subfiletype=0,rowsperstrip=64)

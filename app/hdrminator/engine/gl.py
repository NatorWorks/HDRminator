# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
"""OpenGL-Rechenkern. Nutzt EGL ohne Fenster, daher gleich auf X11 und Wayland."""
import os,math,numpy as np
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOFT=('llvmpipe','softpipe','swrast','software')
def _score(r):
    s=r.lower()
    if any(x in s for x in SOFT): return 0
    if 'nvidia' in s or 'geforce' in s or 'quadro' in s or 'rtx' in s: return 40
    if 'arc' in s and 'intel' in s: return 32
    if 'radeon rx' in s or 'radeon pro' in s or 'radeon r9' in s: return 35
    if 'radeon' in s or 'amd' in s or 'ati ' in s: return 25
    return 20
class GpuError(RuntimeError): pass
def open_context(want=None):
    """Öffnet die stärkste Grafikkarte (oder die gewählte). Fällt auf Software-Rendering zurück."""
    import moderngl
    found=[];errs=[]
    if want!='cpu':
        for i in range(8):
            try: c=moderngl.create_context(standalone=True,backend='egl',device_index=i,require=330)
            except Exception as e:
                errs.append(str(e))
                if i>3 or 'requested device index' in str(e).lower(): break
                continue
            found.append((c.info['GL_RENDERER'],i)); c.release()
        found=list(dict((n,(n,i)) for n,i in found[::-1]).values())[::-1]
        order=sorted(found,key=lambda f:(f[0]==want)*100+_score(f[0]),reverse=True)
        for n,i in order:
            try: return moderngl.create_context(standalone=True,backend='egl',device_index=i,require=330),[f[0] for f in found]
            except Exception as e: errs.append(str(e))
    else: os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
    for soft in (0,1):
        if soft: os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
        for be in ('egl',None):
            try:
                c=moderngl.create_context(standalone=True,require=330,**({'backend':be} if be else {})); return c,[f[0] for f in found]
            except Exception as e: errs.append(str(e))
    raise GpuError('OpenGL 3.3 ist nicht verfügbar: '+'; '.join(errs[-3:]))
class Renderer:
    MARGIN=12
    def __init__(s,want=None):
        import moderngl; s.m=moderngl; s.ctx,s.gpus=open_context(want); s.name=s.ctx.info['GL_RENDERER']; s.soft=_score(s.name)==0
        vs='#version 330 core\nin vec2 v; out vec2 uv; void main(){uv=v*.5+.5; gl_Position=vec4(v,0.,1.);}'
        s.p=s.ctx.program(vertex_shader=vs,fragment_shader=open(os.path.join(HERE,'data','main.frag'),encoding='utf8').read())
        s.vb=s.ctx.buffer(np.array([-1,-1,3,-1,-1,3],'f4').tobytes()); s.va=s.ctx.vertex_array(s.p,[(s.vb,'2f','v')])
        for i,n in enumerate(['src','mBase','mGain','mMask','mGlow','mBg','lut','curve']):
            if n in s.p: s.p[n].value=i
        s.cur=None; s.maps={}; s.fbo=None; s.src=None; s.srckey=None; s.lutkey=None; s.curvekey=None; s.lut=None; s.curve=None
        s.maxtex=min(s.ctx.info.get('GL_MAX_TEXTURE_SIZE',8192),16384); s._lut(None,None); s._curve([[0,0],[1,1]])
    def u(s,k,v):
        if k in s.p: s.p[k].value=v
    def _tex(s,a,old=None):
        h,w=a.shape[:2]; n=1 if a.ndim==2 else a.shape[2]; a=np.ascontiguousarray(a,dtype=np.float16)
        if old is not None and old.size==(w,h) and old.components==n: old.write(a.tobytes(),alignment=1); return old
        if old is not None: old.release()
        t=s.ctx.texture((w,h),n,a.tobytes(),dtype='f2',alignment=1); t.repeat_x=t.repeat_y=False; t.filter=(s.m.LINEAR,s.m.LINEAR); return t
    def set_maps(s,maps):
        for k in ('base','gain','mask','glow','bg'): s.maps[k]=s._tex(maps[k],s.maps.get(k))
        s.info=maps['info']; s.srckey=None
    def _lut(s,key,L):
        if key==s.lutkey and s.lut is not None: return
        if L is None:
            g=np.linspace(0,1,2,dtype='f4'); b,gg,r=np.meshgrid(g,g,g,indexing='ij'); t=np.stack([r,gg,b],3); lo,hi=(0,0,0),(1,1,1)
        else: t,lo,hi=L
        if s.lut: s.lut.release()
        n=t.shape[0]; s.lut=s.ctx.texture3d((n,n,n),3,np.ascontiguousarray(t,dtype='f2').tobytes(),dtype='f2',alignment=1); s.lut.repeat_x=s.lut.repeat_y=s.lut.repeat_z=False
        s.lut.filter=(s.m.LINEAR,s.m.LINEAR); s.lutinfo=(n,lo,hi); s.lutkey=key
    def _curve(s,pts):
        key=repr(pts)
        if key==s.curvekey: return
        y=curve_table(pts)
        if s.curve: s.curve.release()
        s.curve=s.ctx.texture((256,1),1,y.astype('f2').tobytes(),dtype='f2',alignment=1); s.curve.repeat_x=False; s.curve.filter=(s.m.LINEAR,s.m.LINEAR); s.curvekey=key
    def render(s,tile,tilekey,rect,view,size,px,P,lut=None,plain=False,bits=8,mask=0,aspect=1.5):
        """tile: lineares Bildstück (H,W,3), rect/view: Lage im Gesamtbild 0..1, size: Ausgabegröße (B,H)."""
        if tilekey is None or tilekey!=s.srckey: s.src=s._tex(tile,s.src); s.srckey=tilekey
        h,w=tile.shape[:2]; f2=bits!=8; dt='f2' if f2 else 'f1'
        if s.fbo is None or s.fbo.size!=tuple(size) or s.fdt!=dt:
            if s.fbo: s.ft.release(); s.fbo.release()
            s.ft=s.ctx.texture(size,4,dtype='f4' if f2 else 'f1'); s.fbo=s.ctx.framebuffer([s.ft]); s.fdt=dt
        s.fbo.use(); s.ctx.viewport=(0,0)+tuple(size); s.ctx.disable(s.m.BLEND)
        D=lambda k:P[k]/_DIV[k]
        s._lut(P['lut'] if lut is not None else None,lut); s._curve(P['curve'])
        for i,t in enumerate([s.src,s.maps['base'],s.maps['gain'],s.maps['mask'],s.maps['glow'],s.maps['bg'],s.lut,s.curve]): t.use(i)
        I=s.info; s.u('srcRect',tuple(rect)); s.u('view',tuple(view)); s.u('texel',(1/w,1/h)); s.u('px',float(px)); s.u('aspect',float(aspect)); s.u('plain',plain); s.u('showMask',mask)
        s.u('baseGain',I['gain']); s.u('white',I['white']); s.u('haze',tuple(I['haze'])); s.u('noiseL',I['noise']); s.u('dither',{8:1/255,16:1/65535}.get(bits,0.))
        t,n=D('temp'),D('tint'); wb=np.array([2**(.55*t+.18*n),2**(-.30*n),2**(-.65*t+.18*n)]); wb/=wb@np.array([.2126,.7152,.0722]); s.u('wb',tuple(wb))
        for k in _FL: s.u(k,float(D(k)))
        s.u('mwOn',1. if P['mw'] and I['has_sky'] else 0.); s.u('hsl',[P[f'hsl{i}']/100 for i in range(24)])
        s.u('useCurve',0. if P['curve']==[[0,0],[1,1]] else 1.); s.u('lutN',float(s.lutinfo[0])); s.u('lutLo',s.lutinfo[1]); s.u('lutHi',s.lutinfo[2]); s.u('lutMix',D('lutMix') if lut is not None else 0.)
        s.va.render(s.m.TRIANGLES,vertices=3)
        if f2: a=np.frombuffer(s.fbo.read(components=3,dtype='f4',alignment=1),'f4')
        else: a=np.frombuffer(s.fbo.read(components=3,alignment=1),'u1')
        return a.reshape(size[1],size[0],3)
from .params import L as _L
_DIV={p['k']:p['div'] for p in _L}
_FL=[p['k'] for p in _L if not p['k'].startswith('hsl') and p['k'] not in('temp','tint','lutMix','dn','dnColor')]
def curve_table(pts,n=256):
    """Monotone kubische Kurve (Fritsch-Carlson), kein Überschwingen."""
    x=np.array([p[0] for p in pts],float);y=np.array([p[1] for p in pts],float); keep=np.r_[True,np.diff(x)>1e-4]; x,y=x[keep],y[keep]; q=np.linspace(0,1,n)
    if len(x)<2: return q
    d=np.diff(y)/np.diff(x); m=np.r_[d[0],(d[:-1]+d[1:])/2,d[-1]]
    for i in range(len(d)):
        if d[i]==0: m[i]=m[i+1]=0; continue
        a,b=m[i]/d[i],m[i+1]/d[i]
        if a<0: m[i]=0;a=0
        if b<0: m[i+1]=0;b=0
        r=math.hypot(a,b)
        if r>3: m[i]*=3/r; m[i+1]*=3/r
    k=np.clip(np.searchsorted(x,q)-1,0,len(d)-1); h=np.diff(x)[k]; t=np.clip((q-x[k])/h,0,1)
    r=(2*t**3-3*t**2+1)*y[k]+(t**3-2*t**2+t)*h*m[k]+(-2*t**3+3*t**2)*y[k+1]+(t**3-t**2)*h*m[k+1]
    return np.clip(r,0,1)

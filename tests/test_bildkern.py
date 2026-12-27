# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import sys,os,numpy as np,cv2,tempfile,warnings; sys.path.insert(0,'app'); warnings.simplefilter('error',RuntimeWarning)
from hdrminator.engine import io,core,ai,gl,params as PR,presets as PS,merge
import tifffile,rawpy
from PIL import Image,ImageCms
D=tempfile.mkdtemp(); R=gl.Renderer(); ai.setup(False); bad=0
def ck(n,c,x=''):
    global bad; bad+=not c; print('OK  ' if c else 'FAIL',n,x)
# 1 Neutral = Original, Export in allen Formaten, wieder einlesen
img=io.load('ph/0051.jpg'); doc=core.make_doc(img); P=PR.defaults(); a8=core.export(R,doc,P,bits=8); o=np.asarray(Image.open('ph/0051.jpg').convert('RGB')).astype(int); ck('neutral',np.abs(a8.astype(int)-o).mean()<1.2,np.abs(a8.astype(int)-o).mean())
a16=core.export(R,doc,P,bits=16)
for f,e in(('jpg','.jpg'),('png8','.png'),('png16','.png'),('tif8','.tif'),('tif16','.tif'),('dng','.dng')):
    p=f'{D}/{f}{e}'; io.save(p,f,a16 if f in('png16','tif16','dng') else a8,dict(make='Canon',model='EOS R6',exp=1/250,f=2.8,iso=400,date='2026:12:26 10:00:00')); b=io.load(p); s=io.lin2srgb(b.lin.astype(np.float32)); m=np.abs(np.clip(s,0,1)-a16).mean(); ck('format '+f,b.size==img.size and m<.012,(round(float(m),5),os.path.getsize(p)//1024,b.meta.get('exp'),b.raw))
with rawpy.imread(f'{D}/dng.dng') as r: z=r.postprocess(); ck('DNG in LibRaw',z.shape[:2]==a8.shape[:2],np.abs(z.astype(int)-a8).mean())
e=Image.open(f'{D}/jpg.jpg'); ck('EXIF/ICC',e.info.get('icc_profile') is not None and e.getexif().get_ifd(0x8769).get(0x8827)==400,dict(e.getexif()))
# 2 Kacheln: Export mit kleinen Kacheln muss nahtlos sein
Q=PR.clean(dict(ai=100,hdr=50,smartstruct=100,clarity=40,detailS=50,sharpen=50,micro=40,vibrance=30,radiance=30,vig=-30,skyDrama=40)); A=core.export(R,doc,Q); mt=R.maxtex; R.maxtex=64+217; B=core.export(R,doc,Q); R.maxtex=mt; ck('Kacheln nahtlos',np.abs(A.astype(int)-B).max()<=3,np.abs(A.astype(int)-B).max())
# 3 Extremwerte aller Regler: keine NaN, kein Absturz
for v in('lo','hi'):
    q=PR.clean({p['k']:p[v] for p in PR.L if p['k'] not in('dn','dnColor')}|dict(mw=True)); x=core.export(R,doc,q,bits=16); ck('Extrem '+v,np.isfinite(x).all(),x.mean())
for p in PR.L:
    if p['g']=='mw' or p['k'] in('dn','dnColor','soften','lutMix','vigSize','vigSoft','tShHue','tHiHue','tBal','gradPos','gradSoft','gradRot','warmglow'): continue
    q=PR.defaults(); q[p['k']]=p['hi']; x=core.export(R,doc,q); d=np.abs(x.astype(int)-a8).mean()
    if d<.05 and not p['k'].startswith('hsl'): ck('Regler wirkt: '+p['k'],False,d)
# 4 ICC AdobeRGB-artig, 16 Bit
# 5 Farb-Tiffs: Grau, float, LZW, Big-Endian, orientiert
g=(np.random.default_rng(0).random((120,160))*65535).astype('u2'); tifffile.imwrite(f'{D}/g.tif',g); ck('Grau 16',io.load(f'{D}/g.tif').size==(160,120))
tifffile.imwrite(f'{D}/f.tif',np.random.default_rng(0).random((120,160,3)).astype('f4')*3); x=io.load(f'{D}/f.tif'); ck('Float-HDR',x.raw and x.lin.max()>2.5)
Image.fromarray(a8).save(f'{D}/lzw.tif',compression='tiff_lzw'); x=io.load(f'{D}/lzw.tif'); ck('LZW',np.abs(io.lin2srgb(x.lin.astype('f4'))*255-a8).mean()<1)
Image.fromarray(a8[:200,:300]).convert('CMYK').save(f'{D}/cmyk.tif'); Image.fromarray(a8[:200,:300]).convert('P').save(f'{D}/p.png'); Image.fromarray(a8[:200,:300]).convert('RGBA').save(f'{D}/rgba.png'); Image.fromarray(a8[:200,:300]).convert('L').save(f'{D}/l.jpg')
for f in('cmyk.tif','p.png','rgba.png','l.jpg'): x=io.load(f'{D}/{f}'); ck(f,x.size==(300,200))
ex=Image.Exif(); ex[274]=6; Image.fromarray(a8[:200,:300]).save(f'{D}/o.jpg',exif=ex); ck('Drehung',io.load(f'{D}/o.jpg').size==(200,300))
open(f'{D}/k.jpg','wb').write(b'kaputt'); open(f'{D}/k.cr3','wb').write(b'kaputt'*100)
for f in('k.jpg','k.cr3','fehlt.nef'):
    try: io.load(f'{D}/{f}'); ck('kaputt '+f,False)
    except io.LoadError as e: ck('kaputt '+f,True,str(e)[:70])
# 6 RAW-Proben
for f in sorted(os.listdir('gh/raw/rawpy-main/test')):
    if f.lower().endswith(('.cr2','.nef','.kdc','.x3f')):
        try: x=io.load('gh/raw/rawpy-main/test/'+f); ck('RAW '+f,x.lin.max()>0,(x.size,x.meta.get('model'),x.meta.get('exp')))
        except Exception as e: ck('RAW '+f,'M0054' in f,e)
# 7 Belichtungsreihe: künstliche Szene, 5 Aufnahmen, verwackelt, bewegtes Objekt
rg=np.random.default_rng(1); base=io.load('ph/0574.jpg').lin.astype('f4'); L=np.log2(base@ai.LW+.002); m=cv2.GaussianBlur(L,(0,0),30); S=base*2**(m-m.mean())[...,None]*.6; h,w=S.shape[:2]; T=[]
for k,ev in enumerate((-4,-2,0,2,4)):
    M=np.float32([[1,0,rg.uniform(-14,14)],[0,1,rg.uniform(-10,10)]]) if k!=1 else np.float32([[1,0,0],[0,1,0]]); a=cv2.getRotationMatrix2D((w/2,h/2),0 if k==1 else rg.uniform(-.6,.6),1).astype('f4'); s=S.copy(); cv2.circle(s,(150+130*k,h-90),24,(.5,.05,.05),-1); s=cv2.warpAffine(cv2.warpAffine(s,M,(w,h),borderMode=2),a,(w,h),borderMode=2)*2.**ev; s=np.clip(s+rg.normal(0,1,s.shape)*np.sqrt(np.maximum(s,0)*2e-4+1e-6),0,1); T.append(io.Img(s.astype('f2'),dict(exp=2.**ev/60,iso=100,f=8.),raw=True,name=str(k)))
for al,gh in((1,.6),(0,0.)):
    x=merge.merge(imgs=list(T),do_align=al,deghost=gh); r=np.log2((4*x.lin.astype('f4')@ai.LW+.002)[30:-30,30:-30]/(S@ai.LW+.002)[30:-30,30:-30]); rows=r[:h-200]; Sy=(S@ai.LW)[30:-30,30:-30][:h-200]; print([(q,round(float(np.median(rows[(Sy>q)&(Sy<=q*4)])),2),round(float(np.percentile(np.abs(rows[(Sy>q)&(Sy<=q*4)]),95)),2)) for q in(.0005,.002,.008,.03,.12,.5,2.,8.) if ((Sy>q)&(Sy<=q*4)).sum()>50]); print('merge align',al,'warn',x.warn,'span',x.span,'Fehler EV median/p95',np.median(np.abs(rows-np.median(rows))),np.percentile(np.abs(rows-np.median(rows)),95)); 
    if al: ck('HDR-Reihe',np.percentile(np.abs(rows-np.median(rows)),95)<.35 and x.warn==0); X=x
d=core.make_doc(X); cv2.imwrite('t2_merge.jpg',np.hstack([(np.clip(T[2].lin.astype('f4'),0,1)**(1/2.2)*255).astype('u1'),core.export(R,d,PR.defaults()),core.export(R,d,PR.clean(dict(ai=90,hdr=30,smartstruct=40)))])[:,:,::-1])
# 8 LUT
open(f'{D}/i.cube','w').write('TITLE "x"\nLUT_3D_SIZE 2\n'+'\n'.join(f'{r} {g} {b}' for b in(0,1) for g in(0,1) for r in(0,1))); t=PS.parse_cube(f'{D}/i.cube'); ck('LUT neutral',np.abs(R.render(doc.img.mips[-1].astype('f4'),None,(0,0,1,1),(0,0,1,1),(300,200),1,{**P,'lut':'q'},t).astype(int)-R.render(doc.img.mips[-1].astype('f4'),None,(0,0,1,1),(0,0,1,1),(300,200),1,P).astype(int)).max()<=2)
for bt in('LUT_3D_SIZE 3\n0 0 0\n','quatsch','LUT_3D_SIZE x\n','LUT_1D_SIZE 2\n0 0 0\nnan 1 1\n'):
    open(f'{D}/b.cube','w').write(bt)
    try: PS.parse_cube(f'{D}/b.cube'); ck('LUT kaputt',False)
    except ValueError as e: ck('LUT kaputt',True,str(e))
open(f'{D}/1d.cube','w').write('LUT_1D_SIZE 3\n0 0 0\n.6 .5 .4\n1 1 1\n'); t=PS.parse_cube(f'{D}/1d.cube')[0]; ck('1D-LUT',abs(t[32,32,32]-np.array([.6,.5,.4])).max()<.01)
for k in PS.luts(): 
    if PS.get_lut(k) is None: ck('LUT '+k,False)
for b in PS.B:
    c=PS.merge_preset(None,b[3]); bad_k=[k for k in b[3] if k not in c]
    if bad_k or any(c[k]!=v for k,v in b[3].items() if k!='curve'): ck('Look '+b[1],False,[(k,v,c.get(k)) for k,v in b[3].items() if c.get(k)!=v])
# 9 Entrauschen
for _ in range(6):
    n=ai.denoise(doc.img.lin,1.,.5,.8); ck('Entrauschen',n.shape==doc.img.lin.shape and np.isfinite(n).all() and np.abs(n-doc.img.lin).mean()<.05)
print('FEHLER' if bad else 'ALLES OK',bad)

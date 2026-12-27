# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import cv2,numpy as np,glob,os,tarfile
sys_path='app'; import sys; sys.path.insert(0,'app')
from hdrminator.engine.presets import parse_cube
O='app/hdrminator/data/luts'; os.makedirs(O,exist_ok=True)
for f in os.listdir(O): os.remove(O+'/'+f)
B='gh/hc/hald-clut-master/HaldCLUT/'; N=25
def w(name,t,cred):
    n=t.shape[0]
    with open(f'{O}/{name}.cube','w') as f:
        f.write(f'# {cred}\nTITLE "{name}"\nLUT_3D_SIZE {n}\n'); f.write('\n'.join('%.4f %.4f %.4f'%tuple(x) for x in t.reshape(-1,3))+'\n')
skip={'HorrorBlue','ColorNegative'}
for src,cred in((glob.glob(B+'Film Simulation/Color/CreativePack-1/*.png'),'RawTherapee Film Simulation Collection (Pat David, Pavlov Dmitry, Michael Ezra), CC BY-SA 4.0, umgerechnet'),(glob.glob(B+'PictureFX/*/*.png'),'PictureFX CLUTs (Marc Roovers, digicrea.be), CC BY-SA 4.0, umgerechnet')):
    for p in sorted(src):
        n=os.path.basename(p)[:-4]
        if n in skip: continue
        a=cv2.imread(p,cv2.IMREAD_UNCHANGED); m=65535. if a.dtype==np.uint16 else 255.; a=(a[...,[2,1,0]] if a.ndim==3 else np.repeat(a[...,None],3,2)).astype(np.float32)/m; L=round(a.shape[0]**(2/3)); t=a.reshape(L,L,L,3)
        q=np.linspace(0,L-1,N); from scipy.ndimage import map_coordinates; g=np.stack(np.meshgrid(q,q,q,indexing='ij')); t=np.stack([map_coordinates(t[...,c],g,order=1) for c in range(3)],3)
        w(n,t,cred)
for tg,pat,cred in(('gh/Cray5TP_lut-looks.tgz','looks/','lut-looks (Cray5TP), MIT'),('gh/slaycamera_luts.tgz','luts/','slaycamera/luts (slay), CC BY 4.0'),('gh/sfi0zy_street-monochrome.tgz','lut/','Street Monochrome (Ivan Bogachev), CC BY 4.0')):
    with tarfile.open(tg) as T:
        for m in T:
            if m.isfile() and m.name.endswith('.cube') and pat in m.name:
                n=os.path.basename(m.name)[:-5]; d='/tmp/q.cube'; open(d,'wb').write(T.extractfile(m).read()); t,lo,hi=parse_cube(d); L=t.shape[0]; k=min(L,N) ; from scipy.ndimage import map_coordinates; q=np.linspace(0,L-1,k); g=np.stack(np.meshgrid(q,q,q,indexing='ij')); t=np.stack([map_coordinates(t[...,c],g,order=1) for c in range(3)],3) if L>N else t; print(n,L,lo,hi); w(n.replace('_',' ').title() if '_' in n else n,t,cred)
        lic=[m for m in T.getmembers() if m.name.endswith('LICENSE')]; print(T.extractfile(lic[0]).read()[:200])
fs=sorted(os.listdir(O)); print(len(fs),fs); [parse_cube(f'{O}/{f}') for f in fs]

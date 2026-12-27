# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import ncnn,cv2,numpy as np,glob,os,labels as B
net=ncnn.Net(); D=glob.glob('gh/Sky*/')[0]
net.load_param(D+'skysegsmall_sim-opt-fp16.param');net.load_model(D+'skysegsmall_sim-opt-fp16.bin')
os.makedirs('sky_t',exist_ok=True)
def run(a):
    out=0
    for fl in(0,1):
        b=a[:,::-1].copy() if fl else a
        m=ncnn.Mat.from_pixels_resize(b,ncnn.Mat.PixelType.PIXEL_BGR2RGB,b.shape[1],b.shape[0],384,384)
        m.substract_mean_normalize([.485*255,.456*255,.406*255],[1/.229/255,1/.224/255,1/.225/255])
        ex=net.create_extractor(); ex.input('input.1',m); _,o=ex.extract('1959'); o=np.array(o).squeeze()
        out=out+(o[:,::-1] if fl else o)
    return out/2
def gf(I,p,r,e):
    f=lambda x:cv2.boxFilter(x,-1,(r,r)); mI,mp=f(I),f(p); a=(f(I*p)-mI*mp)/(f(I*I)-mI*mI+e); b=mp-a*mI; return f(a)*I+f(b)
ids=[i for i in range(len(glob.glob('ph/*.jpg'))) if B.cls(i)!=5]
tiles=[]
for i in ids:
    a=cv2.imread(f'ph/{i:04d}.jpg'); m=cv2.resize(run(a),(a.shape[1],a.shape[0])).astype(np.float32)
    g=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    m=np.clip((np.clip(gf(g,m,25,1e-3),0,1)-.5)*3+.5,0,1); cv2.imwrite(f'sky_t/{i:04d}.png',(m*255).astype(np.uint8))
    k=min(160/a.shape[1],118/a.shape[0]); s=cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); mm=cv2.resize(m,(s.shape[1],s.shape[0]))[...,None]
    s=(s*(1-.65*mm)+np.array([200,0,255])*.65*mm).astype(np.uint8); t=np.zeros((120,162,3),np.uint8); t[:s.shape[0],:s.shape[1]]=s
    cv2.putText(t,str(i),(2,12),0,.42,(0,0,0),3);cv2.putText(t,str(i),(2,12),0,.42,(0,255,255),1); tiles.append(t)
for s in range(0,len(tiles),132):
    q=tiles[s:s+132]; q+=[np.zeros((120,162,3),np.uint8)]*(132-len(q)); cv2.imwrite(f'ov{s//132}.jpg',np.vstack([np.hstack(q[r*12:r*12+12]) for r in range(11)]),[1,86])
print(len(ids),{B.CLS[c]:sum(B.cls(i)==c for i in range(len(glob.glob('ph/*.jpg')))) for c in range(6)})

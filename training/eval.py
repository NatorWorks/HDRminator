# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import torch,data,net,numpy as np,labels as B,cv2,sys
torch.set_num_threads(2); m=net.DynaNet(False); m.load_state_dict(torch.load('dyna.pt')); m.eval()
im,sk,w=data.load(); T=[i for i in range(data.N) if data.is_test(i) and i not in B.MW] + sorted(data.RT)
C=np.zeros((6,6),int); iou=[];acc=[]; fp=[];tp=[]; pr={}
from torch import no_grad
def run(x):
    e=data.encode(x).transpose(2,0,1)
    with no_grad(): a=m(torch.from_numpy(np.stack([e,e[:,:,::-1].copy()]))); 
    s=torch.sigmoid(a[0]).numpy(); return (s[0]+s[1][:,:,::-1])/2,(a[1][0,0].numpy()+a[1][1,0].numpy()[:,::-1])/2,a[2].mean(0).numpy()
G=[]
for i in T:
    x=data.l2[cv2.resize(im[i],(256,256),interpolation=3)]; s,g,l=run(x); c=int(l[:6].argmax()); C[B.cls(i),c]+=1; p=1/(1+np.exp(-l[6])); P=np.exp(l[:6]-l[:6].max());P/=P.sum(); y=cv2.resize(sk[i],(128,128),interpolation=3)/255.
    det=p>.5 and P[2]>.35 and (s[0]*s[1]).mean()>.004
    (tp if i in B.MW else fp).append((i,bool(det),round(float(p),2)))
    if w[i]==1 and y.mean()>.02: a=s[0]>.5;b=y>.5; iou.append((a&b).sum()/max(1,(a|b).sum())); iou[-1]<.85 and print('schwach',i,round(iou[-1],2),B.CLS[B.cls(i)],[round(float(z),2) for z in P]); acc.append((a==b).mean())
    if B.cls(i)!=5:
        r=np.random.default_rng(i); 
        for _ in range(3):
            xd,t=data.degrade(r,x,.45 if B.cls(i) in(2,3) else 1.); 
            if not np.any(t): continue
            _,q,_=run(np.minimum(xd,4)); q=cv2.resize(q,(256,256),interpolation=2); Y=np.clip(xd@data.LW,1e-4,None); glob=np.log2(.18/np.exp(np.log(Y).mean())); G.append((np.abs(t).mean(),np.abs(t-q).mean(),np.abs(t-glob).mean()))
print('Szene richtig',C.trace(),'/',C.sum(),round(C.trace()/C.sum(),3));print(C)
f=[t for t in tp];print('echte Milchstrassen (nie trainiert):',f); print('Fehlalarme',sum(a[1] for a in fp),'/',len(fp),[a for a in fp if a[1]])
print('Himmel IoU mittel',np.mean(iou),'Median',np.median(iou),'n',len(iou),'Pixel richtig',np.mean(acc)); G=np.array(G); print('Belichtungsfehler EV: ohne',G[:,0].mean(),' KI',G[:,1].mean(),' globale Automatik',G[:,2].mean(),len(G))

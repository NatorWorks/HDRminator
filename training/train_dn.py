# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,glob,time,sys,cv2,os
torch.set_num_threads(2)
class RauschNet(nn.Module):
    def __init__(s,c=48,n=7):
        super().__init__(); s.i=nn.Conv2d(16,c,3,1,1); s.b=nn.ModuleList([nn.Conv2d(c,c,3,1,1) for _ in range(n)]); s.o=nn.Conv2d(c,12,3,1,1); nn.init.zeros_(s.o.weight); nn.init.zeros_(s.o.bias)
    def forward(s,x):
        y=F.leaky_relu(s.i(F.pixel_unshuffle(x,2)),.1)
        for k in range(0,len(s.b)-1,2): y=y+F.leaky_relu(s.b[k+1](F.leaky_relu(s.b[k](y),.1)),.1)
        y=F.leaky_relu(s.b[-1](y),.1) if len(s.b)%2 else y
        return x[:,:3]+F.pixel_shuffle(s.o(y),2)
def lin(a): a=a.astype(np.float32)/255; return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
class DS:
    def __init__(s,n,ids,seed): s.n=n;s.ids=ids;s.seed=seed;s.c={}
    def __len__(s): return s.n
    def __getitem__(s,k):
        r=np.random.default_rng(s.seed*10**7+k); i=int(s.ids[r.integers(len(s.ids))])
        if i not in s.c:
            if len(s.c)>260: s.c.pop(next(iter(s.c)))
            s.c[i]=cv2.imread(f'ph/{i:04d}.jpg')[:,:,::-1]
        a=s.c[i]; h,w=a.shape[:2]; P=80; y=r.integers(0,h-P+1);x=r.integers(0,w-P+1); q=lin(a[y:y+P,x:x+P])*2**r.uniform(-3.,.4)
        if r.random()<.5: q=q[:,::-1]
        if r.random()<.5: q=q.transpose(1,0,2)
        if r.random()<.22:                                    # Sterne, damit sie erhalten bleiben
            m=np.zeros((P,P,3),np.float32); n=r.integers(5,60); am=np.minimum((r.pareto(1.3,n)+.2)*.04,1.5); t=r.uniform(-.3,.3,(n,1)); m[r.integers(0,P,n),r.integers(0,P,n)]=am[:,None]*np.concatenate([1+t,np.ones((n,1)),1-t],1); q=q*2**r.uniform(-4,-1)+cv2.GaussianBlur(m,(0,0),r.uniform(.5,1.1))*3
        q=np.clip(q,0,1); s0=r.uniform(.0,.12)**1.0; g=r.normal(0,1,q.shape).astype(np.float32)
        if r.random()<.65:                                    # Demosaicing verschmiert das Rauschen örtlich
            sg=r.uniform(.35,.95); g=cv2.GaussianBlur(g,(0,0),sg); g/=g.std()+1e-6
        if r.random()<.5: L=r.uniform(.2,.8); g=g*(1-L)+g.mean(2,keepdims=True)*L*1.5; g/=g.std()+1e-6
        g=g*np.array([r.uniform(.9,1.5),1,r.uniform(.9,1.7)],np.float32)
        var=(2*s0)**2*q+(r.uniform(0,1)*s0)**2*.25; nq=np.maximum(q+g*np.sqrt(var),0)
        e,c=np.sqrt(np.minimum(nq,1)),np.sqrt(q); d=(e[:-1,:-1]+e[1:,1:]-e[:-1,1:]-e[1:,:-1])/2; lvl=float(np.clip(s0*r.uniform(.8,1.3),.0,.2))
        return np.concatenate([e.transpose(2,0,1),np.full((1,P,P),lvl)]).astype(np.float32),c.transpose(2,0,1).astype(np.float32)
if __name__=='__main__':
    N=len(glob.glob('ph/*.jpg')); ids=[i for i in range(N) if i%6]; ST=int(sys.argv[1]); BS=24
    m=RauschNet(); o=torch.optim.Adam(m.parameters(),2e-3); sch=torch.optim.lr_scheduler.OneCycleLR(o,2e-3,total_steps=ST,pct_start=.08); dl=torch.utils.data.DataLoader(DS(ST*BS,ids,5),BS,num_workers=1,prefetch_factor=8); ema={k:v.clone() for k,v in m.state_dict().items()}; t=time.time();A=B=0
    for k,(x,y) in enumerate(dl):
        p=m(x); L=torch.sqrt((p-y)**2+1e-5).mean(); o.zero_grad(); L.backward(); nn.utils.clip_grad_norm_(m.parameters(),1.); o.step(); sch.step(); A+=float(((p-y)**2).mean());B+=float(((x[:,:3]-y)**2).mean())
        for q,v in m.state_dict().items(): ema[q].lerp_(v,.004 if k>400 else .05)
        if k%200==199: print(k+1,f'PSNR {-10*np.log10(A/200):.2f} (vorher {-10*np.log10(B/200):.2f}) {(time.time()-t)/(k+1):.3f}s/it',flush=True); A=B=0
        if k%1000==999 or k==ST-1: torch.save(ema,'rausch.pt')

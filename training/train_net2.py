# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import torch,torch.nn.functional as F,data,net,time,sys,numpy as np
torch.set_num_threads(2); BS=16; STEPS=int(sys.argv[1]); 
m=net.DynaNet(); m.load_state_dict(torch.load('dyna_v1.pt')); enc=[p for n,p in m.named_parameters() if n.startswith('e.')]; dec=[p for n,p in m.named_parameters() if not n.startswith('e.')]
o=torch.optim.AdamW([{'params':enc},{'params':dec}],lr=1e-3,weight_decay=2e-4)
sch=torch.optim.lr_scheduler.OneCycleLR(o,[2.5e-4,1.2e-3],total_steps=STEPS,pct_start=.12)
dl=torch.utils.data.DataLoader(data.DS(STEPS*BS,29),BS,num_workers=2,prefetch_factor=6); ema={k:v.clone() for k,v in m.state_dict().items()}
cw=torch.tensor([1.,1.2,1.1,1.4,1.4,.8]); t=time.time(); A=np.zeros(5)
def loss(out,y,w,c,p):
    s,g,l=out; sm=s[:,0];S=torch.sigmoid(sm); b=F.binary_cross_entropy_with_logits(sm,y[:,0],reduction='none').mean((1,2)); i=(S*y[:,0]).sum((1,2));u=(S+y[:,0]).sum((1,2)); d=1-(2*i+20)/(u+20)
    L1=((b+.5*d)*w[:,0]).mean(); L2=((F.binary_cross_entropy_with_logits(s[:,1],y[:,1],reduction='none')*(1+3*y[:,1])).mean((1,2))*w[:,1]).mean()
    G=F.interpolate(g,scale_factor=4.,mode='bilinear',align_corners=False)[:,0]; dG=G-y[:,2]; L3=(F.smooth_l1_loss(G,y[:,2],reduction='none',beta=.2).mean((1,2))*w[:,2]).mean()
    L4=F.cross_entropy(l[:,:6],c,weight=cw,label_smoothing=.05); L5=F.binary_cross_entropy_with_logits(l[:,6],p*.96+.02); return [L1,1.2*L2,1.0*L3,.35*L4,.4*L5]
if __name__=='__main__':
    m.train()
    for k,(x,y,w,c,p) in enumerate(dl):
        ls=loss(m(x),y,w,c,p); L=sum(ls); o.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(),2.); o.step(); sch.step(); A+=[float(v) for v in ls]
        de=min(.998,(k+1)/(k+20)); sd=m.state_dict()
        for q in ema:
            if ema[q].dtype.is_floating_point: ema[q].lerp_(sd[q],1-de)
            else: ema[q].copy_(sd[q])
        if k%50==49: print(k+1,np.round(A/50,3),f'{(time.time()-t)/(k+1):.2f}s/it',flush=True); A[:]=0
        if k%500==499 or k==STEPS-1: torch.save(ema,'dyna.pt')

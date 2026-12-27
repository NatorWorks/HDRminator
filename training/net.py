# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import sys,torch,torch.nn as nn,torch.nn.functional as F
sys.path.insert(0,'gh/bb/mobilenetv2.pytorch-master/models/imagenet')
from mobilenetv2 import mobilenetv2
def dw(i,o): return nn.Sequential(nn.Conv2d(i,i,3,1,1,groups=i,bias=False),nn.BatchNorm2d(i),nn.ReLU6(True),nn.Conv2d(i,o,1,bias=False),nn.BatchNorm2d(o),nn.ReLU6(True))
class DynaNet(nn.Module):
    def __init__(s,pre=True):
        super().__init__(); m=mobilenetv2(width_mult=.75)
        if pre: m.load_state_dict(torch.load('gh/bb/mobilenetv2.pytorch-master/pretrained/mobilenetv2_0.75-dace9791.pth',map_location='cpu'))
        c=m.features[0][0]; n=nn.Conv2d(4,c.out_channels,3,2,1,bias=False); n.weight.data.zero_(); n.weight.data[:,:3]=c.weight.data; m.features[0][0]=n
        f=m.features; ch=lambda k:f[k].conv[-1].num_features
        s.e=nn.ModuleList([f[:2],f[2:4],f[4:7],f[7:14],f[14:]]); C=[ch(1),ch(3),ch(6),ch(13),ch(17)]
        D=[24,32,48,96]; s.l=nn.ModuleList([nn.Conv2d(a,b,1) for a,b in zip(C[:4],D)]); s.top=nn.Conv2d(C[4],96,1); s.ctx=nn.Conv2d(C[4],96,1)
        s.d=nn.ModuleList([dw(96,48),dw(48,32),dw(32,24),dw(24,24)]); s.o=nn.Conv2d(24,2,3,1,1); s.g=nn.Sequential(dw(32,24),nn.Conv2d(24,1,3,1,1))
        s.c=nn.Linear(C[4],96); s.c2=nn.Linear(96,7)
    def forward(s,x):
        f=[]
        for e in s.e: x=e(x); f.append(x)
        p=F.adaptive_avg_pool2d(x,1); y=s.top(x)+s.ctx(p); fe=None
        for k in(3,2,1,0):
            y=F.interpolate(y,scale_factor=2.,mode='bilinear',align_corners=False)+s.l[k](f[k]); 
            y=s.d[3-k](y)
            if k==2: fe=y          # Stride 8: Belichtungskarte
        g=s.g(fe); return s.o(y),g,s.c2(F.relu(s.c(p.flatten(1))))

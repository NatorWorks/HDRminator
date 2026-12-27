# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import torch,net,train_dn,sys,os,subprocess,shutil,re
def ex(m,x,n):
    m.eval(); os.makedirs('ex',exist_ok=True); t=torch.jit.trace(m,x); p=f'ex/{n}.pt'; t.save(p); sh=','.join(map(str,x.shape))
    r=subprocess.run(['./train/bin/pnnx',p,f'inputshape=[{sh}]','fp16=1'],capture_output=True,text=True); print(r.stdout[-300:],r.stderr[-300:])
    d='app/hdrminator/data/ki'; os.makedirs(d,exist_ok=True); shutil.copy(f'ex/{n}.ncnn.param',f'{d}/{n}.param'); shutil.copy(f'ex/{n}.ncnn.bin',f'{d}/{n}.bin'); print(n,os.path.getsize(f'{d}/{n}.bin'))
a=net.DynaNet(False); b=train_dn.RauschNet()
if os.path.exists('dyna.pt'): a.load_state_dict(torch.load('dyna.pt'))
if os.path.exists('rausch.pt'): b.load_state_dict(torch.load('rausch.pt'))
which=sys.argv[1:] or ['dyna','rausch']
if 'dyna' in which: ex(a,torch.randn(1,4,256,256),'dyna')
if 'rausch' in which: ex(b,torch.randn(1,4,128,128),'rausch')

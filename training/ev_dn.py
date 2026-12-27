# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import torch,numpy as np,cv2,train_dn as T,glob
m=T.RauschNet(); m.load_state_dict(torch.load('rausch.pt')); m.eval(); N=len(glob.glob('ph/*.jpg')); d=T.DS(300,[i for i in range(N) if i%6==0],99); A=[]
for k in range(300):
    x,y=d[k]
    with torch.no_grad(): p=m(torch.from_numpy(x[None]))[0].numpy()
    u=(np.clip(x[:3].transpose(1,2,0),0,1)*255).astype('u1'); h=float(np.clip(x[3,0,0]*255,1,40)); n=cv2.fastNlMeansDenoisingColored(u,None,h,h,5,15).transpose(2,0,1)/255.; P=lambda a:-10*np.log10(((a-y)**2).mean()+1e-9); A.append((P(x[:3]),P(n),P(p)))
print('ungesehene Fotos, PSNR: verrauscht %.2f  klassisch (NLM) %.2f  KI %.2f'%tuple(np.mean(A,0)))

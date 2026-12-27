# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import cv2,glob,os,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
fs=[f for f in glob.glob('wp/**/*',recursive=True) if os.path.isfile(f) and not os.path.islink(f) and f.lower().rsplit('.',1)[-1] in('jpg','jpeg','png','webp') and os.path.getsize(f)>60000]
fs.sort(key=lambda f:-os.path.getsize(f))
H=[];keep=[]
os.makedirs('ph',exist_ok=True)
for f in fs:
    try:
        im=Image.open(f); 
        if min(im.size)<600: continue
        if im.mode in('RGBA','LA','P'): continue
        im.draft('RGB',(1200,1200)); im=im.convert('RGB'); im.thumbnail((1024,1024),Image.LANCZOS)
    except Exception as e: print(f,e); continue
    a=np.asarray(im); g=cv2.resize(cv2.cvtColor(a,cv2.COLOR_RGB2GRAY),(17,16),interpolation=cv2.INTER_AREA).astype(int)
    h=(g[:,1:]>g[:,:-1]).ravel()
    c=cv2.resize(a,(4,4),interpolation=cv2.INTER_AREA).astype(float)
    if any((h!=q[0]).sum()<44 for q in H): continue
    H.append((h,c)); n=len(keep); im.save(f'ph/{n:04d}.jpg',quality=93); keep.append(f)
open('ph/list.txt','w').write('\n'.join(keep)); print(len(keep))

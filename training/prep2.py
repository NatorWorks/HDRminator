# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Sascha Pape
import cv2,glob,os,numpy as np
from PIL import Image,ImageOps
Image.MAX_IMAGE_PIXELS=None
fs=[f for f in glob.glob('gh/x/**/*',recursive=True) if f.lower().endswith(('.jpg','.jpeg','.png')) and os.path.getsize(f)>60000]
keep=open('ph/list.txt').read().split('\n');n0=len(keep);H=[]
def hs(im):
    g=cv2.resize(cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2GRAY),(17,16),interpolation=cv2.INTER_AREA).astype(int);return (g[:,1:]>g[:,:-1]).ravel()
for f in sorted(glob.glob('ph/*.jpg')): H.append(hs(Image.open(f)))
for f in sorted(fs):
    try:
        im=Image.open(f); im.draft('RGB',(1400,1400)); im=ImageOps.exif_transpose(im)
        if im.mode in('RGBA','LA','P'): continue
        im=im.convert('RGB'); im.thumbnail((1024,1024),Image.LANCZOS)
    except Exception as e: continue
    h=hs(im)
    if any((h!=q).sum()<44 for q in H): continue
    H.append(h); im.save(f'ph/{len(keep):04d}.jpg',quality=93); keep.append(f)
open('ph/list.txt','w').write('\n'.join(keep)); print(n0,len(keep))

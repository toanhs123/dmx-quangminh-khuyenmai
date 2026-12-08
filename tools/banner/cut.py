from PIL import Image, ImageDraw, ImageFilter
import glob, numpy as np
from collections import deque
for f in sorted(glob.glob('*.png')):
  if f.endswith('_a.png'): continue
  im=Image.open(f).convert('RGBA'); a=np.array(im)
  if Image.open(f).mode!='RGBA':
    h,w=a.shape[:2]; rgb=a[:,:,:3].astype(int)
    white=(rgb.min(axis=2)>=240)&((rgb.max(axis=2)-rgb.min(axis=2))<12)
    bg=np.zeros((h,w),bool); q=deque()
    for x in range(w):
      for y in (0,h-1):
        if white[y,x] and not bg[y,x]: bg[y,x]=1;q.append((y,x))
    for y in range(h):
      for x in (0,w-1):
        if white[y,x] and not bg[y,x]: bg[y,x]=1;q.append((y,x))
    while q:
      y,x=q.popleft()
      for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
        ny,nx=y+dy,x+dx
        if 0<=ny<h and 0<=nx<w and white[ny,nx] and not bg[ny,nx]: bg[ny,nx]=1;q.append((ny,nx))
    alpha=np.where(bg,0,255).astype('uint8')
    al=Image.fromarray(alpha).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    im.putalpha(al)
  im=im.crop(im.getbbox()); im.save(f.replace('.png','_a.png')); print(f, im.size)

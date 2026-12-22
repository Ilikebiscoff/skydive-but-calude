import json,sys,time
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0,'src'); import hands as h
from PIL import Image,ImageFilter,ImageOps
rd=h.Reader(); L=Path('tests/lab'); BI=Image.BICUBIC
def up(im,k): return im.resize((round(im.width*k),round(im.height*k)),BI)
V={'now k2':lambda im:(up(im,min(2,(3e6/im.width/im.height)**.5)),min(2,(3e6/im.width/im.height)**.5)),
 'k1':lambda im:(im,1),'k1.5':lambda im:(up(im,1.5),1.5),'k3':lambda im:(up(im,3),3),'k0.67':lambda im:(up(im,.67),.67),
 'gray inv k2':lambda im:(ImageOps.invert(up(im,2).convert('L')),2),
 'k1 blur1':lambda im:(im.filter(ImageFilter.GaussianBlur(1)),1),'k2 blur2':lambda im:(up(im,2).filter(ImageFilter.GaussianBlur(2)),2),
 'k2 blur3':lambda im:(up(im,2).filter(ImageFilter.GaussianBlur(3)),2),'k2 median5':lambda im:(up(im,2).filter(ImageFilter.MedianFilter(5)),2),
 'bright k2':lambda im:(ImageOps.invert(up(im.convert('L').point(lambda v:max(0,v-120)*2),2)),2),
 'bright k2 blur2':lambda im:(ImageOps.invert(up(im.convert('L').point(lambda v:max(0,v-120)*2),2)).filter(ImageFilter.GaussianBlur(2)),2)}
score={}
for f in sorted(L.glob('*.png')):
    im=Image.open(f).convert('RGB'); rows=json.loads(f.with_suffix('.json').read_text())
    for name,fn in V.items():
        t=time.time(); pic,k=fn(im); found=h.lines_of(rd(pic),k); d=time.time()-t; good=0; bad=[]
        for l,tt,r,b,want in rows:
            if want=='World Name box': want='New World'
            if want in('My survival','New World'): b=tt+24*(b-tt)//68
            got=' '.join(i.name for i in sorted((i for i in found if l<=i.centre[0]<r and tt<=i.centre[1]<b),key=lambda i:i.rect[0]))
            if got==want: good+=1
            else: bad.append(f'{want} -> {got}')
        s=score.setdefault(name,[0,0,0,0,[]]); s[0]+=good; s[1]+=len(rows); s[2]+=d; s[3]+=1; s[4]+= [f'{f.stem}: '+' | '.join(bad)] if bad else []
top=sorted(score.items(),key=lambda x:-x[1][0])
for n,s in top: print(f'== {n}: {s[0]}/{s[1]} {s[2]/s[3]:.2f}s each')
for n,s in top[:3]+[('now k2',score['now k2'])]: print('\n####',n,*s[4],sep='\n')

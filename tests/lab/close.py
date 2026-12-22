import json,sys,time
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0,'src'); import hands as h
from PIL import Image,ImageOps,ImageFilter
rd=h.Reader(); L=Path('tests/lab'); BI=Image.BICUBIC; tot={}
T={'plain':lambda c:c,'bright':lambda c:ImageOps.invert(c.convert('L').point(lambda v:max(0,v-120)*2)),'auto':lambda c:ImageOps.autocontrast(ImageOps.invert(c.convert('L')),cutoff=1),'mid':lambda c:ImageOps.invert(c.convert('L').point(lambda v:max(0,min(255,(v-90)*4))))}
for f in sorted(L.glob('*.png')):
    im=Image.open(f).convert('RGB'); rows=json.loads(f.with_suffix('.json').read_text())
    for l,t,r,b,want in rows:
        if want not in('Delete','Edit','Allow Commands: OFF','Quit Game','Cancel','Singleplayer'): continue
        x,y=(l+r)//2,(t+b)//2; out=[]
        for w,hh in((90,24),(150,32),(200,50)):
            for k in (1,2,3,4):
                c=im.crop((x-w,y-hh,x+w,y+hh)); c=c.resize((c.width*k,c.height*k),BI)
                for n,fn in T.items():
                    s=time.time(); got=[' '.join(q[0] for q in ln) for ln in rd(fn(c))]; d=time.time()-s
                    ok=any(h.sounds_risky(g) for g in got) if want in('Delete','Allow Commands: OFF') else any(h.misread(want.lower(),g.lower()) for g in got)
                    e=tot.setdefault((w,k,n),{}).setdefault(want,[0,0]); e[0]+=ok; e[1]+=1
                    if want=='Delete' and w==150: out.append(f'{k}{n[0]}:{"/".join(got)}')
        if out: print(f.stem,' '.join(out)[:400])
for key,v in sorted(tot.items(),key=lambda i:-i[1]['Delete'][0]-i[1]['Allow Commands: OFF'][0]): print(key,{a:f'{b[0]}/{b[1]}' for a,b in v.items()})

# the real close_up and readings, on still pictures of every size, clicking a bit off the middle too
import json,sys,time,collections; from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0,'src'); import hands as h
from PIL import Image
pc=h.PC(h.Shared()); pc.learn_to_read(); pc.over=lambda w: []; H=h.Hands(pc,pc.s); win=h.Window(1,'g.exe','G','GLFW30'); good=collections.Counter(); al=collections.Counter(); ts=[]; missed=[]; extra=collections.Counter()
for f in sorted(Path('tests/lab').glob('*.png')):
    im=Image.open(f).convert('RGB'); pc.client=lambda w: (0,0,*im.size); pc._grab=lambda b: im.crop((b['left'],b['top'],b['left']+b['width'],b['top']+b['height'])); pc.read={}; pc.second={}
    H.items=dict(enumerate(pc.words(1)))
    for l,t,r,b,want in json.loads(f.with_suffix('.json').read_text()):
        if want in('World Name box','My survival','New World'): continue
        for off in (0,-.2,.2):
            x,y=round((l+r)/2+off*(r-l)),(t+b)//2; s=time.time(); got=H.readings(x,y,win); ts.append(time.time()-s)
            risky=any(h.sounds_risky(i.name) for i in got); size=f.stem.split('_')[1]
            if want in('Delete','Allow Commands: OFF'): al[want,size,off]+=1; good[want,size,off]+=risky; risky or missed.append((f.stem,off,[i.name for i in got]))
            else: al['harmless']+=1; good['harmless']+=not risky; risky and extra.update([f'{want}: {[i.name for i in got if h.sounds_risky(i.name)]}'])
for k in al: print(k,f'{good[k]}/{al[k]}')
print('time',sum(ts)/len(ts),max(ts)); print('missed',missed); print('asked for nothing',extra)

import sys,time,ctypes,collections; sys.path.insert(0,'src'); ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)); import hands as h
from PIL import Image,ImageOps,ImageFilter
sys.stdout.reconfigure(encoding='utf-8'); pc=h.PC(h.Shared()); rd=h.Reader(); w=pc.u.FindWindowW(None,'Minecraft 1.21.4'); L,T0,_,_=pc.client(w)
T={'plain':lambda c:c,'grey':lambda c:ImageOps.invert(c.convert('L')),'auto':lambda c:ImageOps.autocontrast(ImageOps.invert(c.convert('L')),cutoff=1),'bright':lambda c:ImageOps.invert(c.convert('L').point(lambda v:max(0,v-120)*2)),'mid':lambda c:ImageOps.invert(c.convert('L').point(lambda v:max(0,min(255,(v-90)*4)))),'hard':lambda c:c.convert('L').point(lambda v:0 if v>165 else 255)}
hit=collections.Counter(); says={}; N=4
for off in range(N):
    x,y=L+347+off*4-6,T0+444
    im=pc._grab({'left':x-160,'top':y-40,'width':320,'height':80})
    for W in (50,65,80,110,150):
        for hh in (16,24,32):
            for k in (1,2,3,4,6):
                c=im.crop((160-W,40-hh,160+W,40+hh))
                for n,fn in T.items():
                    big=fn(c).resize((c.width*k,c.height*k),Image.BICUBIC); pad=ImageOps.expand(big,20,fill=big.getpixel((2,2)))
                    for p,pic in (('',big),('+pad',pad)):
                        if min(pic.size)<40: continue
                        got=' '.join(q[0] for ln in rd(pic) for q in ln); key=(W,hh,k,n+p); says.setdefault(key,[]).append(got); hit[key]+=h.sounds_risky(got)
    time.sleep(.4)
print(sum(v>0 for v in hit.values()),'of',len(hit),'ways ever read it')
for key,v in hit.most_common(24): print(v,key,says[key])
by=collections.Counter()
for (W,hh,k,n),v in hit.items(): by['W',W]+=v; by['h',hh]+=v; by['k',k]+=v; by[n]+=v
print(by.most_common())

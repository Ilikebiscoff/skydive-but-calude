import sys,time,ctypes; sys.path.insert(0,'src'); ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)); import hands as h
sys.stdout.reconfigure(encoding='utf-8'); from pathlib import Path
s=h.Shared(); pc=h.PC(s); pc.learn_to_read(); w=pc.u.FindWindowW(None,'Minecraft 1.21.4'); pc.focus(w); time.sleep(.4); H=h.Hands(pc,s); win=H.scan(); print(win,H.drawn,pc.client(w),pc.rect(w),pc.rest); r=pc.client(w)
for dx,dy in ((347,444),(269,300),(367,444),(327,444)):
    for hover in (0,1):
        x,y=r[0]+dx,r[1]+dy; hover and (pc.mouse(x,y,'none',False,False,None),time.sleep(.3)); H.dirty=True; H.scan(); near=H.nearby(x,y); t=time.time(); got=H.readings(x,y,win); print(dx,dy,'hover' if hover else '',near and near.name,[i.name for i in got],any(h.sounds_risky(i.name) for i in got),f'{time.time()-t:.2f}'); print('   ',[[i.name for i in f] for f in pc.close_up(w,x,y)])
print(h.LOG.read_text(encoding='utf-8')[-300:])

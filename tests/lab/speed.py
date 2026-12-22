import sys,time,ctypes; sys.path.insert(0,'src'); ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)); import hands as h
pc=h.PC(h.Shared()); pc.learn_to_read(); w=pc.u.FindWindowW(None,'Minecraft 1.21.4'); print('window',w,pc.client(w)); sys.stdout.reconfigure(encoding='utf-8')
real=pc.recognise; n=[0]
def rec(*a): n[0]+=1; return real(*a)
pc.recognise=rec
for name,f in (('after an action',lambda: pc.words(w,True)),('while waiting',lambda: (pc.read.__setitem__(w,(*pc.read[w][:4],0)),pc.words(w,False))[1]),('close up',lambda: pc.close_up(w,pc.client(w)[0]+347,pc.client(w)[1]+444))):
    ts=[]; n[0]=0
    for i in range(6): t=time.time(); out=f(); ts.append(time.time()-t); time.sleep(.1)
    print(name,' '.join(f'{t:.2f}' for t in ts),'s, readings:',n[0],[getattr(i,'name',[j.name for j in i] if isinstance(i,list) else i) for i in out][-8:])

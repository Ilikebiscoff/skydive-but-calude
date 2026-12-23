import ctypes, sys; ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)); sys.path.insert(0,'src'); import hands as h
a=h.App(); fits={}
for n in h.App.PAGES: a.open(n); a.root.update(); p=a.pages[n]; fits[n]=p.winfo_reqheight(),p.winfo_height()
print('ALL PASSED' if all(x<=y for x,y in fits.values()) else 'FAILED',fits,flush=True); import os; os._exit(0)

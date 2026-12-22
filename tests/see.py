"""Ways to see the screen, timed and sized on real apps: python tests/see.py <folder with hands.py>. Windows only."""
import io, os, statistics, subprocess, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace'); sys.path.insert(0, sys.argv[1]); import ctypes; ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)); import hands as h
pc = h.PC(h.Shared()); H = h.Hands(pc, pc.s); pc.load_apps(); a = pc.a; rows = []
def jpg(img): b = io.BytesIO(); w = min(h.SHOT_WIDTH, img.width); s = img.resize((w, round(img.height * w / img.width))); s.save(b, 'JPEG', quality=75); return s
def way(app, name, fn, cost, n=7):
    try:
        t = []
        for _ in range(n): s = time.perf_counter(); out = fn(); t.append((time.perf_counter() - s) * 1000)
        rows.append((app, name, statistics.median(t), cost(out)))
    except Exception as e: print(app, name, 'FAILED', type(e).__name__, str(e)[:100])
text = lambda s: len(s) // 4; pic = lambda s: s.width * s.height // 750; none = lambda _: 0  # roughly what each costs Claude to read
def window():
    img, l, t = pc.shot(); x = pc.rect(pc.target().hwnd); return img.crop((max(x[0] - l, 0), max(x[1] - t, 0), min(x[2] - l, img.width), min(x[3] - t, img.height)))
def one_by_one(root):  # without asking for everything in one go
    arr = a.ElementFromHandle(root).FindAll(4, pc.cond); return [pc.item(arr.GetElement(i), cached=False) for i in range(min(arr.Length, 660))]
buttons = None
for k in (50000, 50002, 50003, 50004, 50005, 50007, 50011, 50013, 50019):
    c = a.CreatePropertyCondition(30003, k); buttons = c if buttons is None else a.CreateOrCondition(buttons, c)
for app, open_, thing in (('calculator', {'op': 'open', 'name': 'calculator'}, 'Equals'), ('web page', {'op': 'url', 'url': 'https://en.wikipedia.org/wiki/Computer'}, 'Search'), ('files', {'op': 'open', 'name': 'file explorer'}, 'Back')):
    H.run('do', {'actions': [open_]}); time.sleep(3); w = pc.target().hwnd; H.scan(); it = next((i for i in H.items.values() if h.plain(i.name) == h.plain(thing)), None) or next(iter(H.items.values())); print(app, pc.info(w), len(H.items), 'things; checking', it.kind, it.name)
    way(app, 'check one thing again', lambda: pc.again(it), none); print('   recheck gives', pc.again(it))
    way(app, 'only what changed', lambda: H.describe(), text); way(app, 'list, one word', lambda: H.only(it.name), text); way(app, 'whole list', lambda: H.describe(full=True), text)
    way(app, 'buttons only', lambda: a.ElementFromHandle(w).FindAllBuildCache(4, buttons, pc.cache).Length, none); way(app, 'list asked one by one', lambda: one_by_one(w), none, 3)
    way(app, 'picture of the window', lambda: jpg(window()), pic); way(app, 'picture of the screen', lambda: jpg(pc.shot()[0]), pic)
    try:
        import winocr; way(app, 'reading text from a picture', lambda: winocr.recognize_pil_sync(window(), 'en')['text'], text, 3)
    except ImportError: print('no winocr')
for r in rows: print(f'{r[0]:<11} {r[1]:<28} {r[2]:7.0f} ms  about {r[3]:5} tokens')
sys.stdout.flush(); os._exit(0)

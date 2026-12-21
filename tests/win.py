"""Runs the real Windows code on a real Windows desktop."""
import ctypes, os, sys, time, traceback, subprocess, threading, wave
from pathlib import Path
sys.path.insert(0, '.')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import hands_win as h
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
out = Path('results'); out.mkdir(exist_ok=True)
bad = 0
def check(name):
    def wrap(fn):
        global bad
        t = time.time()
        try: r = fn(); print(f'PASS {name} ({time.time()-t:.2f}s) {r if r is not None else ""}', flush=True)
        except Exception: bad += 1; print(f'FAIL {name}\n{traceback.format_exc()}', flush=True)
    return wrap
S = h.Shared(); box = {}
do = lambda *a: box['H'].run('do', {'actions': list(a)})[0]
def worker():
    @check('start PC')
    def _(): box['pc'] = h.PC(S); box['H'] = h.Hands(box['pc'], S)
    if 'pc' not in box: return
    pc, H = box['pc'], box['H']
    @check('monitors')
    def _(): return h.screens()
    @check('app list')
    def _():
        e = time.time()+45
        while pc.apps is None and time.time() < e: time.sleep(.1)
        assert pc.apps; return len(pc.apps), [a for a in pc.apps if 'note' in a.lower() or 'calc' in a.lower()]
    @check('windows')
    def _(): return [(pc.info(x).exe, pc.info(x).title) for x in pc.all()]
    f = Path('note.txt'); f.write_text('')
    subprocess.Popen(['notepad.exe', str(f)]); time.sleep(4)
    @check('front window')
    def _(): w = pc.front(); assert 'notepad' in w.exe, w; return w
    @check('read')
    def _(): r = H.describe(True); assert '[' in r; return '\n' + r[:900]
    @check('scan speed')
    def _(): H.scan(); t=time.time(); H.scan(); return f'{(time.time()-t)*1000:.0f} ms'
    @check('type and save')
    def _():
        r = do({'op':'type','text':'milk, eggs £2 – café 🎉\nbread'}, {'op':'key','keys':'ctrl+s'}); time.sleep(1.5)
        got = f.read_text(encoding='utf-8', errors='replace'); assert 'milk, eggs £2 – café 🎉' in got and 'bread' in got, (got, r); return repr(got)
    @check('click by name')
    def _(): r = do({'op':'click','name':'File'}); assert 'clicked File' in r, r; r2 = do({'op':'key','keys':'escape'}); return '\n' + r[:700]
    @check('scroll')
    def _(): r = do({'op':'scroll','direction':'down'}); assert 'scrolled' in r, r
    @check('look')
    def _(): r = H.run('look', {}); assert isinstance(r[1], bytes), r; (out/'look.jpg').write_bytes(r[1]); return r[0]
    @check('open already-open app')
    def _(): r = do({'op':'open','name':'notepad'}); assert 'opened' in r, r; return r[:120]
    @check('one screen: move window')
    def _():
        w = pc.front().hwnd; sw, sh = pc.u.GetSystemMetrics(0), pc.u.GetSystemMetrics(1)
        S.box = (sw//2, 0, sw, sh); pc.u.SetWindowPos(w, None, 0, 0, sw//2-40, 400, 4)
        assert not pc.here(w); pc.bring_here(w); assert pc.here(w), pc.rect(w); r = pc.rect(w); S.box = None; return r
    @check('delete is held')
    def _():
        pc.ask = lambda q: (box.setdefault('q', []).append(q), False)[1]
        r = do({'op':'key','keys':'shift+delete'}); assert 'declined' in r and box['q'], r
    @check('terminal blocked')
    def _():
        subprocess.Popen(['cmd.exe', '/k', 'title Hands test'], creationflags=0x10); time.sleep(2.5)
        w = pc.target(); r = do({'op':'type','text':'x'}); assert 'blocked' in r, (w, r); return w.exe
    subprocess.run('taskkill /f /fi "WINDOWTITLE eq Hands test*"', shell=True, capture_output=True)
    @check('real ask box says no on timeout')
    def _():
        r = pc.u.MessageBoxTimeoutW(None, 'Test?', 'Hands', 0x50134, 0, 1500); assert r != 6; return r
    subprocess.run('taskkill /f /im notepad.exe', shell=True, capture_output=True)
    @check('menu has no doubles')
    def _():
        subprocess.Popen(['notepad.exe', str(f)]); time.sleep(2); r = do({'op':'click','name':'File'}); assert r.count('Page Setup') == 1, r; do({'op':'key','keys':'escape'})
    subprocess.run('taskkill /f /im notepad.exe', shell=True, capture_output=True)
    @check('launch calculator and use it')
    def _():
        r = do({'op':'open','name':'calculator'}, {'op':'click','name':'Seven'}, {'op':'click','name':'Plus'}, {'op':'click','name':'Eight'}, {'op':'click','name':'Equals'})
        assert '15' in H.describe(True), r; return r[:300]
    @check('browser: open a page')
    def _():
        r = do({'op':'url','url':'https://example.com'}, {'op':'wait','name':'Example Domain','seconds':15}); d = H.describe(True); assert 'Example Domain' in d, (r, d); return '\n' + d[:900]
    @check('browser: address bar')
    def _():
        t = time.time(); r = do({'op':'key','keys':'ctrl+l'}, {'op':'type','text':'https://www.python.org','enter':True}, {'op':'wait','name':'Downloads','seconds':15}); assert 'waited for Downloads' in r, r; return '\n' + r[:700]
    @check('browser: scan speed')
    def _(): H.scan(); t=time.time(); H.scan(); return f'{(time.time()-t)*1000:.0f} ms, {len(H.items)} items'
    @check('browser: look')
    def _(): r = H.run('look', {}); (out/'browser.jpg').write_bytes(r[1])
t = threading.Thread(target=worker); t.start(); t.join(330)
if t.is_alive(): bad += 1; print('FAIL worker hung')

@check('speech')
def _():
    ps = ("Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
          "$f=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono);"
          "$s.SetOutputToWaveFile((Join-Path (Get-Location) 's.wav'),$f); $s.Speak('Open Spotify, and play some jazz. Then turn the volume down a little bit.'); $s.Dispose()")
    subprocess.run(['powershell','-NoProfile','-Command',ps], check=True)
    import numpy as np
    w = wave.open('s.wav'); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype('float32')/32768
    heard = []; sh = h.Shared(); e = h.Ears(sh, heard.append)
    end = time.time()+240
    while not e.model and time.time() < end: time.sleep(.2)
    assert e.model, 'no model'
    c = h.Chopper(e.phrase, e.speaking); a = np.concatenate([np.zeros(16000,'float32'), a, np.zeros(16000,'float32')])
    for i in range(0, len(a)-480, 480): c.feed(a[i:i+480])
    end = time.time()+60
    while sh.transcribing and time.time() < end: time.sleep(.1)
    assert 'jazz' in ' '.join(heard).lower(), heard; return heard

@check('bar, drawings and shortcuts')
def _():
    h.Brain.start = lambda s: None
    a = h.App(voice=False); a.s.ui.put(('ready', None)); a.s.ui.put(('marks', ([('box', (200,200,400,260), 'Click here')], 10)))
    got = {}
    def shot():
        import mss, mss.tools
        with mss.MSS() as m: g = m.grab(m.monitors[1]); mss.tools.to_png(g.rgb, g.size, output=str(out/'bar_hidden_from_screenshots.png'))
        u = ctypes.windll.user32; u.GetAncestor.restype = ctypes.c_void_p
        for w in (a.root, a.over): u.SetWindowDisplayAffinity(ctypes.c_void_p(u.GetAncestor(ctypes.c_void_p(w.winfo_id()), 2)), 0)
        a.root.after(500, shot2)
    def shot2():
        import mss, mss.tools
        with mss.MSS() as m: g = m.grab(m.monitors[1]); mss.tools.to_png(g.rgb, g.size, output=str(out/'bar.png'))
        got['last'] = a.s.last_user; a.root.destroy()
    a.root.after(1500, shot); a.root.mainloop(); return got
print('FAILED' if bad else 'ALL PASSED', bad); sys.stdout.flush(); os._exit(1 if bad else 0)

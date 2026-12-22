"""How long things take: python tests/speed.py <folder with hands.py>. Run after e2e.py, which leaves the recording
and the stand-in Claude app behind. Compare two versions on the same machine."""
import ctypes, os, statistics, subprocess, sys, threading, time, wave
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace'); ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
sys.path.insert(0, sys.argv[1]); import hands as h, numpy as np
mid = lambda v: f'{statistics.median(v):.2f}s  ({", ".join(f"{x:.2f}" for x in v)})'
SENT = Path('speed.txt').resolve(); SENT.write_text('')
subprocess.Popen([str(Path('fake/claude.exe').resolve()), str(Path('tests/fake').resolve()), '--no-sandbox'], env=dict(os.environ, SENT=str(SENT))); time.sleep(6)
h.save_settings(live=False, screen=0, screens=None)
w = wave.open('s.wav'); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype('float32') / 32768
a = a[:np.nonzero(np.abs(a) > .01)[0][-1] + 1]  # up to the last sound
e = h.Ears(h.Shared()); e.load(); h.Ears.start = lambda s: None
b = h.Bar(); b.alone = -999; E = b.ears; E.model = e.model; E.load = lambda: None; threading.Thread(target=E.work, daemon=True).start(); talk, typed = [], []
def feed():
    t = time.time()
    for i in range(10**6):
        if not E.on: return
        x = a[i * 480:i * 480 + 480]
        if len(x) < 480: T.setdefault('end', time.time()); x = np.random.normal(0, .0005, 480).astype('float32')
        E.chop.feed(x); time.sleep(max(0, t + (i + 1) * .03 - time.time()))
def mic():
    E.on = not E.on
    if E.on: E.chop = h.Chopper(E.phrase, E.speaking); threading.Thread(target=feed, daemon=True).start()
    else: E.chop.flush()
    return E.on
E.toggle = mic; E.lost = lambda: False; T = {}
def again():
    n = len(SENT.read_text().splitlines())
    if T and n > T['n']:
        (talk if T['kind'] == 'talk' else typed).append(time.time() - T['end']); T.clear(); b.root.after(5500, again); return  # (its Stop button goes after 4s)
    if not T:
        if len(talk) >= 4 and len(typed) >= 4: b.root.destroy(); return
        T.update(n=n, kind='talk' if len(talk) <= len(typed) else 'typed')
        if T['kind'] == 'talk': b.summon(talk=False); b.toggle_mic()
        else: T['end'] = time.time(); b.send('open notepad and write hello')
    b.root.after(20, again)
b.root.after(4000, again); b.root.after(150000, b.root.destroy); b.root.mainloop()
print('from your last word to Claude getting it:', mid(talk)); print('typing it into Claude:', mid(typed)); print('  got:', SENT.read_text().splitlines()[:2])
pc = h.PC(h.Shared()); hands = h.Hands(pc, pc.s); pc.load_apps(); times = {'loose': [], 'calc': []}
for _ in range(5):
    hands.run('do', {'actions': [{'op': 'open', 'name': 'calculator'}]})
    t = time.time(); r = hands.run('do', {'actions': [{'op': 'click', 'name': 'recall'}]}); times['loose'].append(time.time() - t)
    t = time.time(); r2 = hands.run('do', {'actions': [{'op': 'click', 'name': n} for n in ('7', 'Add', '8', 'Equals')]}); times['calc'].append(time.time() - t)
print('clicking something by part of its name:', mid(times['loose']), r[0][:40].replace('\n', ' ')); print('four clicks:', mid(times['calc']), r2[0][:60].replace('\n', ' '))
# a game with a moving background: click in it by name, and see what comes next
game = subprocess.Popen([str(Path(sys.executable).with_name('pythonw.exe')), 'tests/moving.py']); time.sleep(4); took, bad = [], []
import tkinter  # noqa: F401,E402
for n in range(6):
    front = ctypes.windll.user32.FindWindowW(None, 'Moving game'); pc.focus(front); name, after = (('Singleplayer', 'Create New World'), ('Back', 'Multiplayer'))[n % 2]
    t = time.time(); r = hands.run('do', {'actions': [{'op': 'click', 'name': name}, {'op': 'wait', 'seconds': 3}]}); took.append(time.time() - t); after in r[0] or bad.append(r[0][:200])
print('a click in a game that never stops moving, and a 3s pause:', mid(took), bad); game.kill()
sys.stdout.flush(); os._exit(0)

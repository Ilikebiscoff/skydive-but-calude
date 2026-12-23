"""Ctrl+Alt+H over a full-screen game, on Windows: python tests/fullscreen.py. Run it after e2e.py, which leaves the stand-in
Claude app behind. The "game" is a borderless window on top of everything that notices when it loses the keyboard."""
import ctypes, functools, os, subprocess, sys, tempfile, threading, time
from pathlib import Path
print = functools.partial(print, flush=True); sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)); sys.path.insert(0, sys.argv[1]); import hands as h
bad = 0
def ok(name, good, extra=''):
    global bad; bad += not good; print('PASS' if good else 'FAIL', name, str(extra)[:500])
tmp = Path(tempfile.gettempdir()); lost, exe = tmp / 'lost.txt', tmp / 'biggame.exe'; lost.unlink(missing_ok=True); exe.unlink(missing_ok=True)
(tmp / 'biggame.cs').write_text(r'''using System; using System.IO; using System.Drawing; using System.Windows.Forms;
class G : Form { G() { Text = "Big game"; FormBorderStyle = FormBorderStyle.None; Bounds = Screen.PrimaryScreen.Bounds; StartPosition = FormStartPosition.Manual; TopMost = true; BackColor = Color.DarkGreen;
Deactivate += (s, e) => File.AppendAllText(@"LOST", "x"); } [STAThread] static void Main() { Application.Run(new G()); } }'''.replace('LOST', str(lost)), encoding='utf-8')
print(subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe', '/nologo', '/target:winexe', f'/out:{exe}', str(tmp / 'biggame.cs')], capture_output=True, text=True).stdout[-500:])
sent = Path('full.txt').resolve(); sent.write_text(''); fake = Path('fake/claude.exe')
if fake.exists(): subprocess.Popen([str(fake.resolve()), str(Path('tests/fake').resolve()), '--no-sandbox'], env=dict(os.environ, SENT=str(sent))); time.sleep(6)
h.save_settings(live=False, screen=0, screens=None, talk='always')
class Mic:   # no sound card here
    on, live, model, pick, apps = False, False, 1, 'auto', None
    def toggle(s): s.on = not s.on; return s.on
    def __getattr__(s, n): return lambda *a, **k: None
real = h.Ears; h.Ears = lambda s: Mic(); rang, b = [], None
pc = h.PC(h.Shared()); u = pc.u  # before the pop-up's own, or both would set up Windows' reader at once
real_focus, real_mouse = h.PC.focus, h.PC.mouse
def spy(name, real):
    def f(s, *a):
        r = real(s, *a); print('log:', name, a[:3], 'front now', (lambda w: (w.exe, w.title[:30]))(s.info(s.u.GetForegroundWindow() or 0))); return r
    return f
h.PC.focus, h.PC.mouse = spy('focus', real_focus), spy('mouse', real_mouse)
b = h.Bar(); b.alone = -999; b.chime = rang.append
front = lambda: pc.u.GetForegroundWindow()
def press(k): pc.key(['ctrl', 'alt'], k)
def play():
    try:
        time.sleep(4)
        if sys.argv[2] == 'warm': c = h.claude_window(pc); print('log: warm', [i.kind for i in pc.scan(c)], [i.kind for i in b.pc.scan(c)] if 0 else '')
        if sys.argv[2] == 'nogame': time.sleep(1); print('log: plain', h.type_into_claude(pc, 'hello there'), repr(sent.read_text()))
        ok('an ordinary desktop is no game', b.playing() is None)
        subprocess.Popen([str(exe)]); end = time.time() + 15; g = None
        while time.time() < end and not g: time.sleep(.3); g = u.FindWindowW(None, 'Big game')
        time.sleep(1); pc.focus(g); time.sleep(1.5); ok('it knows a full-screen game is in front', b.playing() == g, (b.playing(), g)); lost.unlink(missing_ok=True)
        b.heard_key = 0; press('h'); time.sleep(.8); ok('a key pressed by a program is ignored', not b.ears.on and not rang, rang)
        # now as if the game hid its keys from the usual way of hearing them
        type(b).heard_key = property(lambda s: 0.0, lambda s, v: None)
        press('h'); time.sleep(.8); ok('Ctrl+Alt+H is heard through Windows itself', b.ears.on, rang); ok('with a sound', rang == ['listening'], rang)
        ok('the game keeps the keyboard', front() == g and not lost.exists(), front()); ok('the strip is showing', b.mode == 'strip', b.mode)
        subprocess.run([sys.executable, 'snap.py', 'results/fullscreen.png']) if Path('snap.py').exists() else None
        import types
        old_scan = h.PC.scan
        def kids(w):
            out = []
            @pc.enum
            def each(c, _): out.append((c, pc.info(c).cls[-28:], bool(u.IsWindowVisible(c)), pc.rect(c))); return True
            u.EnumChildWindows(w, each, 0); return out
        def scan(s, w):
            r = old_scan(s, w)
            if s.info(w).exe == 'claude.exe': print('log: scan', round(time.time() % 1000, 1), len(r), [i.kind for i in r][:9], kids(w), dict(s.warmed))
            return r
        h.PC.scan = scan
        rang.clear(); press('x'); time.sleep(.8); ok('Ctrl+Alt+X stops it', not b.ears.on and b.halted, b.ears.on)
        b.s.last_speech = time.time() + 60; press('h'); time.sleep(.6); b.pending.append('which planet is the biggest one'); press('h'); end = time.time() + 12
        if fake.exists():
            while time.time() < end and not sent.read_text(): time.sleep(.1)
            time.sleep(1.2); ok('pressing it again sends to Claude', 'which planet is the biggest one' in sent.read_text(), sent.read_text()[-200:]); ok('with a sound', 'sent' in rang, rang); ok('and the game is back in front', front() == g and not u.IsIconic(g), front())
        else: time.sleep(.3); ok('pressing it again stops listening', not b.ears.on)
        subprocess.run(['taskkill', '/f', '/im', 'biggame.exe'], capture_output=True); time.sleep(1.5); b.game = 0; press('x'); time.sleep(.3)
        ok('no game: not one any more', b.playing() is None)
    except Exception as e: ok('no errors', False, repr(e))
    b.root.after(0, b.root.destroy)
threading.Thread(target=play, daemon=True).start(); b.root.after(90000, b.root.destroy); b.root.mainloop()
print('LOG'); print(*['log: '+l for l in h.LOG.read_text(encoding='utf-8').splitlines()][-25:], sep='\n'); print(*[l for l in h.LOG.read_text(encoding='utf-8').splitlines() if 'Ctrl+Alt+H' in l or 'shortcuts' in l][-4:], sep='\n'); print('ALL PASSED' if not bad else f'FAILED {bad}'); os._exit(0)

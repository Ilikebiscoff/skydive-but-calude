"""Does Hands know when something has loaded? python tests/loading.py <folder with hands.py>, on Windows. Slow pages in each
browser, and an app with progress bars. Each knows when it's really ready: how long after that does Hands answer, and is
the answer the finished screen? Give it an old version to compare."""
import ctypes, functools, http.server, os, subprocess, sys, tempfile, threading, time
from pathlib import Path
print = functools.partial(print, flush=True); sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
sys.path.insert(0, sys.argv[1]); import hands as h
old, bad, late, ready = sys.argv[1] != 'src', 0, [], [0.0]
class Slow(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        kind = s.path.strip('/').split('?')[0]
        if kind.startswith('fav'): s.send_error(404); return
        if kind == 'late': time.sleep(2.5)       # the site takes its time to answer
        s.send_response(200); s.send_header('Content-Type', 'text/html'); s.end_headers()
        s.wfile.write(f'<title>Page {kind}</title><h1>This is {kind}</h1><progress max=10 value=3></progress><p><a href=/late>Go late</a> <a href=/drip>Go drip</a> <a href=/fast>Go fast</a><p>'.encode()); s.wfile.flush()
        if kind == 'drip': time.sleep(2.5)       # the top is there, and the rest comes later
        s.wfile.write(f'<button>Finished {kind}</button>'.encode()); ready[0] = time.time()
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8123), Slow); threading.Thread(target=srv.serve_forever, daemon=True).start()
pc = h.PC(h.Shared()); H = h.Hands(pc, pc.s); pc.load_apps(); H.log = lambda t: print('     log:', t)
def case(name, *steps, want, most=1.0, never=False):
    global bad
    t = time.time(); ready[0] = 0; out = H.run('do', {'actions': list(steps)})[0]; end = time.time(); after = end - (ready[0] or t); got = want in out
    good = got and (never or -0.05 <= after) and after < most
    bad += not good; print('PASS' if good else 'slow' if old else 'FAIL', f'{name}: answered {after:.2f}s after it was ready ({end - t:.2f}s in all)', '' if got else f'but without "{want}": {out[-500:]!r}')
    if not never: late.append(after if got else None)
click = lambda n: {'op': 'click', 'name': n}
for name, exe in h.browsers().items():
    subprocess.run(['taskkill', '/f', '/im', os.path.basename(exe)], capture_output=True); time.sleep(1)  # or an earlier test's window gets it
    had = set(pc.all()); subprocess.Popen([exe, *([] if name == 'Firefox' else ['--hide-crash-restore-bubble']), '--new-window', 'http://127.0.0.1:8123/fast'], stdout=-3, stderr=-3); end = time.time() + 30; w = None
    while time.time() < end and not w: time.sleep(.3); w = next((x for x in pc.all() if x not in had and pc.workable(x)), None)
    print('==', name); time.sleep(6); pc.focus(w); H.describe(True)
    for kind in ('late', 'drip', 'fast'): case(f'{name}, {kind}', click(f'Go {kind}'), want=f'Finished {kind}', most=1.6)
    case(f"{name}, a name that isn't coming", click('Go drip'), {'op': 'wait', 'name': 'Zebra', 'seconds': 15}, want='Finished drip', most=8, never=True)
    pc.u.PostMessageW(w, 0x10, 0, 0); time.sleep(1.5)
    if not old:  # a browser that takes longer to open its window than Hands stands there waiting for it
        subprocess.run(['taskkill', '/f', '/im', os.path.basename(exe)], capture_output=True); time.sleep(1); w = subprocess.Popen(['notepad.exe']); time.sleep(2)
        real, popen, h.my_apps, pc._await_window = (h.my_apps, pc._await_window), h.no_window, lambda name=name: {'browser': name}, lambda *a: None
        def slowly(cmd, *a, **k): threading.Timer(5, lambda: popen([cmd[0], *([] if name == 'Firefox' else ['--hide-crash-restore-bubble']), *cmd[1:]], *a, **k)).start()
        h.no_window = slowly
        case(f'{name}, slow to open', {'op': 'url', 'url': 'http://127.0.0.1:8123/fast?1'}, {'op': 'wait', 'name': 'Finished fast', 'seconds': 25}, want='found Finished fast', most=4, never=True)
        h.no_window = popen; (h.my_apps, pc._await_window) = real; w.kill()
        subprocess.run(['taskkill', '/f', '/im', os.path.basename(exe)], capture_output=True); time.sleep(1)
done, exe = Path(tempfile.gettempdir()) / 'bars.txt', Path(tempfile.gettempdir()) / 'slowapp.exe'; done.unlink(missing_ok=True); exe.unlink(missing_ok=True)
code = r"""using System; using System.IO; using System.Windows.Forms;
class A : Form { ProgressBar p = new ProgressBar(), song = new ProgressBar(); Label l = new Label(); Timer t = new Timer(); int n; string kind;
A() { Text = "Slow app"; Width = 520; Height = 420; TopMost = true; p.Top = 60; p.Width = 300; p.Visible = false; l.Top = 110; l.Width = 400; l.Text = "Nothing yet"; song.Top = 300; song.Width = 300; song.Value = 40;
Controls.Add(p); Controls.Add(l); Controls.Add(song); int i = 0; foreach (string k in new[] {"Fill", "Spin", "Quick"}) { var b = new Button(); b.Text = k; b.Left = 10 + 100 * i++; b.Top = 10; b.Click += Go; Controls.Add(b); }
t.Interval = 100; t.Tick += (s, e) => { n++; if (p.Style != ProgressBarStyle.Marquee) p.Value = Math.Min(100, n * 4); if (n >= 25) { t.Stop(); p.Visible = false; l.Text = "Finished " + kind; Refresh(); File.WriteAllText(@"DONE", "x"); } }; }
void Go(object s, EventArgs e) { string k = kind = ((Button)s).Text; n = 0; l.Text = "Working on it"; if (k == "Quick") { l.Text = "That was quick"; return; } p.Value = 0; p.Style = k == "Spin" ? ProgressBarStyle.Marquee : ProgressBarStyle.Continuous; p.Visible = true; t.Start(); }
[STAThread] static void Main() { Application.EnableVisualStyles(); Application.Run(new A()); } }""".replace('DONE', str(done))
src = exe.with_suffix('.cs'); src.write_text(code, encoding='utf-8'); print(subprocess.run([r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe', '/nologo', '/target:winexe', f'/out:{exe}', str(src)], capture_output=True, text=True).stdout[-600:])
app = subprocess.Popen([str(exe)]); end = time.time() + 20
while time.time() < end and not (w := pc.u.FindWindowW(None, 'Slow app')): time.sleep(.2)
def stamp():
    while True:
        if done.exists(): ready[0] = done.stat().st_mtime; time.sleep(.1); done.unlink(missing_ok=True)
        time.sleep(.01)
threading.Thread(target=stamp, daemon=True).start(); print('== an app'); time.sleep(1); pc.focus(w); H.describe(True)
case('a bar filling up', click('Fill'), want='Finished Fill'); case('a bar going round', click('Spin'), want='Finished Spin')
case("a click with nothing to wait for, next to a paused song's bar", click('Quick'), want='That was quick', never=True)
case("a name that isn't coming", click('Fill'), {'op': 'wait', 'name': 'Zebra', 'seconds': 15}, want='Finished Fill', most=9, never=True)
app.kill(); fine = [x for x in late if x is not None and x > -.05]
print(f'== finished screens straight away: {len(fine)} of {len(late)}, on average {sum(fine) / max(len(fine), 1):.2f}s after they were ready')
print('ALL PASSED' if not bad else f'FAILED {bad}'); os._exit(0)

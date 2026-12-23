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
    had = set(pc.all()); subprocess.Popen([exe, '--new-window', 'http://127.0.0.1:8123/fast'], stdout=-3, stderr=-3); end = time.time() + 30; w = None
    while time.time() < end and not w: time.sleep(.3); w = next((x for x in pc.all() if x not in had and pc.workable(x)), None)
    print('==', name); time.sleep(6); pc.focus(w); H.run('read_screen', {}) if False else H.describe(True)
    for kind in ('late', 'drip', 'fast'): case(f'{name}, {kind}', click(f'Go {kind}'), want=f'Finished {kind}', most=1.6)
    case(f"{name}, a name that isn't coming", click('Go fast'), {'op': 'wait', 'name': 'Zebra', 'seconds': 12}, want='Finished fast', most=8, never=True)
    pc.u.PostMessageW(w, 0x10, 0, 0); time.sleep(1.5)
ps = Path(tempfile.gettempdir()) / 'bars.ps1'; done = Path(tempfile.gettempdir()) / 'bars.txt'; done.unlink(missing_ok=True)
ps.write_text(r'''Add-Type -A System.Windows.Forms; $f=New-Object Windows.Forms.Form; $f.Text='Slow app'; $f.Width=520; $f.Height=420; $f.TopMost=$true
$p=New-Object Windows.Forms.ProgressBar; $p.Top=60; $p.Width=300; $p.Visible=$false; $l=New-Object Windows.Forms.Label; $l.Top=110; $l.Width=400; $l.Text='Nothing yet'; $f.Controls.Add($p); $f.Controls.Add($l)
$song=New-Object Windows.Forms.ProgressBar; $song.Top=300; $song.Width=300; $song.Value=40; $f.Controls.Add($song)
$script:n=0; $t=New-Object Windows.Forms.Timer; $t.Interval=100; $t.Add_Tick({ $script:n++; if($p.Style -ne 'Marquee'){$p.Value=[Math]::Min(100,$script:n*4)}; if($script:n -ge 25){ $t.Stop(); $p.Visible=$false; $l.Text='All finished'; $f.Refresh(); [IO.File]::WriteAllText('%s','x') } })
$i=0; foreach($k in 'Fill','Spin','Quick'){ $b=New-Object Windows.Forms.Button; $b.Text=$k; $b.Left=10+$i*100; $b.Top=10; $i++; $b.Add_Click({ $l.Text='Working on it'; $script:n=0; if($this.Text -eq 'Quick'){ $l.Text='That was quick' } else { $p.Value=0; $p.Style= if($this.Text -eq 'Spin'){'Marquee'}else{'Continuous'}; $p.Visible=$true; $t.Start() } }); $f.Controls.Add($b) }
$f.ShowDialog()''' % done, encoding='utf-8')
app = subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ps)]); end = time.time() + 20
while time.time() < end and not (w := pc.u.FindWindowW(None, 'Slow app')): time.sleep(.2)
def stamp():
    while True:
        if done.exists(): ready[0] = done.stat().st_mtime; time.sleep(.1); done.unlink(missing_ok=True)
        time.sleep(.01)
threading.Thread(target=stamp, daemon=True).start(); print('== an app'); time.sleep(1); pc.focus(w); H.describe(True)
case('a bar filling up', click('Fill'), want='All finished'); case('a bar going round', click('Spin'), want='All finished')
case("a click with nothing to wait for, next to a paused song's bar", click('Quick'), want='That was quick', never=True)
case("a name that isn't coming", click('Fill'), {'op': 'wait', 'name': 'Zebra', 'seconds': 12}, want='All finished', most=9, never=True)
app.kill(); fine = [x for x in late if x is not None and x > -.05]
print(f'== finished screens straight away: {len(fine)} of {len(late)}, on average {sum(fine) / max(len(fine), 1):.2f}s after they were ready')
print('ALL PASSED' if not bad else f'FAILED {bad}'); os._exit(0)

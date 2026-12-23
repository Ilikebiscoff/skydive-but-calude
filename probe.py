import functools; print = functools.partial(print, flush=True)
import ctypes, http.server, os, re, subprocess, sys, threading, time
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
sys.path.insert(0, 'src'); import hands as h
u = ctypes.windll.user32
class Slow(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        kind = s.path.strip('/').split('?')[0]
        if kind == 'late': time.sleep(4)               # nothing at all for a while
        s.send_response(200); s.send_header('Content-Type', 'text/html'); s.end_headers()
        s.wfile.write(b'<title>Slow page</title><h1>Top part</h1><button>First</button><progress max=10 value=3></progress><div role=progressbar aria-label=Spin></div><main aria-busy=true>b</main>'); s.wfile.flush()
        if kind == 'drip': time.sleep(4)               # the top is there, the rest comes later
        s.wfile.write(b'<button>Last</button>')
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8123), Slow); threading.Thread(target=srv.serve_forever, daemon=True).start()
pc = h.PC(h.Shared()); a = pc.a
def every(hwnd, kinds=(50000, 50031, 50012)):
    out = []
    for k in kinds:
        arr = a.ElementFromHandle(hwnd).FindAll(4, a.CreatePropertyCondition(30003, k))
        for i in range(min(arr.Length, 150)):
            e = arr.GetElement(i)
            try: out.append((k, e.CurrentName, e.GetCurrentPropertyValue(30047) if k == 50012 else e.CurrentAutomationId, e.CurrentItemStatus))
            except Exception: pass
    return out
def io(pid):
    k = ctypes.WinDLL('kernel32'); k.OpenProcess.restype = ctypes.c_void_p; p = k.OpenProcess(0x1000, False, pid)
    c = (ctypes.c_ulonglong * 6)(); t = (ctypes.c_ulonglong * 4)(); ok = k.GetProcessIoCounters(ctypes.c_void_p(p), c); ok2 = k.GetProcessTimes(ctypes.c_void_p(p), ctypes.byref(t, 0), ctypes.byref(t, 8), ctypes.byref(t, 16), ctypes.byref(t, 24)); k.CloseHandle(ctypes.c_void_p(p))
    return ok and c[3], ok2 and (t[2] + t[3]) / 1e7
PROPS = {30005: 'name', 30013: 'help', 30026: 'status', 30037: 'busy?', 30094: 'desc', 30096: 'state', 30102: 'aria'}
def full(hwnd):
    out = {}
    for k in (50000, 50019, 50030, 50020, 50033, 50006):
        try: arr = a.ElementFromHandle(hwnd).FindAll(4, a.CreatePropertyCondition(30003, k))
        except Exception as e: continue
        for i in range(min(arr.Length, 60)):
            e = arr.GetElement(i)
            for p, n in PROPS.items():
                try: out[k, i, n] = str(e.GetCurrentPropertyValue(p))[:80]
                except Exception: pass
    return out
for name, exe in h.browsers().items():
    if name == 'Firefox': continue
    had = set(pc.all()); subprocess.Popen([exe, '--new-window', 'http://127.0.0.1:8123/fast'], stdout=-3, stderr=-3); end = time.time() + 25; w = None
    while time.time() < end and not w: time.sleep(.3); w = next((x for x in pc.all() if x not in had and pc.workable(x)), None)
    print('=====', name, w and pc.info(w).title, flush=True); time.sleep(6); pc.focus(w); pc.scan(w); base = full(w); pid = pc.pid(w)
    for kind in ('late', 'drip'):
        pc.focus(w); pc.key(['ctrl'], 'l'); time.sleep(.3); pc.type('127.0.0.1:8123/' + kind); pc.key([], 'enter'); t = time.time(); was = base
        while time.time() - t < 6:
            t1 = time.time(); now = full(w); diff = {k: (was.get(k), now.get(k)) for k in sorted(set(was) | set(now)) if was.get(k) != now.get(k)}
            if diff: print(f'  {kind} {t1 - t:.1f}s (took {time.time() - t1:.2f})', str(diff)[:1500], flush=True)
            was = now; time.sleep(.3)
    pc.u.PostMessageW(w, 0x10, 0, 0); time.sleep(1)
# an ordinary progress bar, and what the program is using
ps = subprocess.Popen(['powershell', '-NoProfile', '-Command', "Add-Type -A System.Windows.Forms; $f=New-Object Windows.Forms.Form; $f.Text='Bars'; $p=New-Object Windows.Forms.ProgressBar; $p.Value=5; $q=New-Object Windows.Forms.ProgressBar; $q.Style='Marquee'; $q.Top=60; $f.Controls.Add($p); $f.Controls.Add($q); $t=New-Object Windows.Forms.Timer; $t.Interval=500; $t.Add_Tick({ if($p.Value -lt 95){$p.Value+=10} }); $t.Start(); $f.ShowDialog()"])
time.sleep(6); w = u.FindWindowW(None, 'Bars'); print('===== bars', w)
for _ in range(4):
    t = time.time(); print('  ', every(w, (50012,)), f'{time.time() - t:.3f}s', io(pc.pid(w))); time.sleep(.6)
# frozen window
print('hung?', u.IsHungAppWindow(w)); ps.kill()
# Ctrl+Alt+H by Windows itself, and what a full-screen window looks like
got = []
def keys():
    u.RegisterHotKey(None, 1, 0x4003, 72); m = ctypes.wintypes.MSG()
    print('registered; a second time says', bool(u.RegisterHotKey(None, 2, 0x4003, 72)))
    while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0: got.append((m.message, time.time()))
import ctypes.wintypes; threading.Thread(target=keys, daemon=True).start(); time.sleep(.5)
st = ctypes.c_int(); q = lambda: (ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(st)), st.value)[1]
print('state before', q()); full = subprocess.Popen([sys.executable, '-c', "import tkinter as t; r=t.Tk(); r.title('Full'); r.attributes('-fullscreen',True); r.attributes('-topmost',True); r.after(6000,r.destroy); r.mainloop()"]); time.sleep(3)
f = u.FindWindowW(None, 'Full'); pc.focus(f); print('state full', q(), pc.rect(f), h.screens()); pc.key(['ctrl', 'alt'], 'h'); time.sleep(.4); print('hotkey heard', len(got))
os._exit(0)

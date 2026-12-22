"""Does the last version update itself from the real download? python tests/updater.py <old.py> <button|itself|offline>.
Needs Hands set up on this PC already. Puts the old version back first, then updates it like a person would."""
import ctypes, os, subprocess, sys, time, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace'); ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
sys.path.insert(0, 'src'); import hands as h
old, how = Path(sys.argv[1]).read_bytes(), sys.argv[2]; bad = 0; disk = h.HOME / 'hands.py'; pc = h.PC(h.Shared()); u = pc.u
on_disk = lambda: h.version_of(disk.read_text(encoding='utf-8')); text = lambda v: '.'.join(map(str, v)); win = lambda: u.FindWindowW('TkTopLevel', 'Hands')
def ok(name, good, extra=''):
    global bad; bad += not good; print(('PASS ' if good else 'FAIL ') + name, str(extra)[:600], flush=True)
def wait(f, s=60):
    end = time.time() + s
    while time.time() < end:
        if f(): return True
        time.sleep(.2)
    return False
def snap(n): pc.shot()[0].save(f'updater_{how}_{n}.png')
def run(*args, **env): return subprocess.Popen([h.find_uv('uvw'), 'run', '--script', str(disk), *args], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(Path.home()), env={**os.environ, **env})
def fetch(): f = urllib.request.urlopen(h.UPDATE_URL, timeout=20).read().decode('utf-8'); return f, h.version_of(f[f.index(h.MARKER):])
for _ in range(24):  # just after publishing, GitHub can hand out the version before for a few minutes
    feed, live = fetch()
    if live > h.version_of(old.decode('utf-8')): break
    time.sleep(15)
h.close_hands(); time.sleep(2); disk.write_bytes(old); (h.HOME / 'update.py').unlink(missing_ok=True); was = on_disk(); print(f'{text(was)} on this PC, {text(live)} is out')
ok('there is something to update to', live > was)
if how == 'itself':
    server = run('--mcp'); t = time.time(); ok('it updates by itself when Claude starts', wait(lambda: on_disk() == live, 90), f'{time.time() - t:.0f}s')
    ok('the running one carries on meanwhile', server.poll() is None and h.Named('Server').exists()); time.sleep(20)
    run('--open'); ok('the window opens', wait(win, 90)); time.sleep(6); snap('needs_restart'); ok('and knows Claude still has the old one', h.Named(f'Server {text(was)}').exists() and not h.Named(f'Server {text(live)}').exists())
    server.kill(); h.close_hands(); time.sleep(2); run('--mcp'); ok('next time Claude starts, it uses the new one', wait(h.Named(f'Server {text(live)}').exists, 90))
else:
    away = dict(HTTPS_PROXY='http://127.0.0.1:9', https_proxy='http://127.0.0.1:9') if how == 'offline' else {}
    run('--open', **away); ok('the old window opens', wait(win, 90)); time.sleep(8); first = win(); snap('before'); pc.focus(first); time.sleep(.5)
    for x in ['tab'] * (len(h.App.PAGES) if was == h.version_of(f'VERSION = "{h.VERSION}"') else int(sys.argv[3])) + ['tab', 'tab', 'tab', 'enter']: pc.key([], x); time.sleep(.15)
    t = time.time()
    if how == 'offline':
        time.sleep(12); snap('after'); ok('with no internet nothing changes', on_disk() == was and win() == first)
    else:
        ok('the button installs the live version', wait(lambda: on_disk() == live, 90), f'{time.time() - t:.0f}s'); ok('the window comes back as the new one', wait(lambda: win() and win() != first, 120), f'{time.time() - t:.0f}s'); time.sleep(6); snap('after')
ok('what is on this PC is exactly what was published', how == 'offline' or disk.read_text(encoding='utf-8').rstrip() == feed[feed.index(h.MARKER):].replace('\r\n', '\n').rstrip())
log = h.LOG.read_text(encoding='utf-8', errors='replace').splitlines() if h.LOG.exists() else []; print('\n'.join(l for l in log if 'updat' in l.lower())[-800:])
h.close_hands(); print('ALL PASSED' if not bad else f'FAILED {bad}'); sys.stdout.flush(); os._exit(1 if bad else 0)

"""The app window and a real uninstall, on Windows. Run it last: Hands is gone afterwards."""
import ctypes, json, os, subprocess, sys, time, traceback, winreg, zipfile
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
sys.path.insert(0, 'src'); import hands as h
bad = 0
def ok(name, good, extra=''):
    global bad; bad += not good; print(('PASS ' if good else 'FAIL ') + name, str(extra)[:900], flush=True)
def wait(f, s=30):
    e = time.time() + s
    while time.time() < e:
        try:
            if f(): return True
        except PermissionError: pass  # the update is putting the new file in place right now
        time.sleep(.2)
    return False
snap = lambda n: subprocess.run([sys.executable, 'snap.py', f'results/{n}.png'])
def running():
    out = subprocess.run(['powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_Process | ? { $_.CommandLine -like '*\\.hands\\hands.py*' -and $_.Name -match '^(uv|python)' } | % CommandLine"], capture_output=True, text=True).stdout
    return [l for l in out.splitlines() if l.strip() and '--uninstall' not in l]
def installed():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, h.INSTALLED) as k: return winreg.QueryValueEx(k, 'UninstallString')[0]
    except OSError: return ''
try:
    pc = h.PC(h.Shared()); u = pc.u; win = lambda t: u.FindWindowW('TkTopLevel', t)
    srv = json.loads(zipfile.ZipFile(h.EXTENSION).read('manifest.json'))['server']['mcp_config']
    server = subprocess.Popen([srv['command'], *srv['args']], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ok('server is up', wait(h.Named('Server').exists, 60))
    talk = h.Bar.__new__(h.Bar); talk.talk = 'app'; before = talk.can_talk(); held = h.Named('App'); held.create(); ok('talking only works with the window open', not before and talk.can_talk()); held.k.CloseHandle(held.handle)
    a = h.App(); fits = {}
    for n in h.App.PAGES: a.open(n); a.root.update(); p = a.pages[n]; fits[n] = p.winfo_reqheight(), p.winfo_height()
    a.root.destroy(); ok('every page fits in the window', all(need <= has for need, has in fits.values()), fits)
    h.save_settings(live=False)
    # a PC with an older version: press "Install newest update", like a person
    disk = h.HOME / 'hands.py'; code = disk.read_text(encoding='utf-8'); feed = Path('Hands.bat').resolve().as_uri()
    server.kill(); time.sleep(1); h.close_hands(); time.sleep(2)  # (first, or its own look for updates could put a newer file back)
    disk.write_text(code.replace(f'VERSION = "{h.VERSION}"', 'VERSION = "2.9"', 1).replace(h.UPDATE_URL, feed), encoding='utf-8', newline=''); (h.HOME / 'update.py').unlink(missing_ok=True)
    server = subprocess.Popen([srv['command'], *srv['args']], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); wait(h.Named('Server').exists, 60)
    # (the old server fetches updates by itself too, so put the old file back once it has started)
    time.sleep(6); disk.write_text(code.replace(f'VERSION = "{h.VERSION}"', 'VERSION = "2.9"', 1).replace(h.UPDATE_URL, feed), encoding='utf-8', newline='')
    subprocess.Popen([h.find_uv('uvw'), 'run', '--script', str(disk), '--open']); old = wait(lambda: win('Hands'), 60) and win('Hands'); time.sleep(5); snap('app_update')
    if h.version_of(disk.read_text(encoding='utf-8')) == (2, 9):
        pc.focus(old); time.sleep(.5)
        for x in ['tab'] * (len(h.App.PAGES) + 3) + ['enter']: pc.key([], x); time.sleep(.15)
        ok('the update button installs it', wait(lambda: h.version_of(disk.read_text(encoding='utf-8')) == h.version_of(f'VERSION = "{h.VERSION}"'), 60))
        ok('and opens the new window', wait(lambda: win('Hands') and win('Hands') != old, 90)); time.sleep(5); snap('app_stale')
    else: ok('the update button installs it', False, 'the file was already new')
    ok('it knows Claude still has the old one', h.Named('Server').exists() and not h.Named(f'Server {h.VERSION}').exists())
    # restart the real Claude app, and only that
    name = h.match_app('claude', h.start_apps()); subprocess.Popen(['explorer.exe', 'shell:AppsFolder\\' + h.start_apps()[name]]) if name else None
    ok('the real Claude app opens', wait(lambda: h.claude_window(pc), 60)); time.sleep(4); was = pc.pid(h.claude_window(pc))
    where = subprocess.run(['powershell', '-NoProfile', '-Command', f'(Get-Process -Id {was}).Path'], capture_output=True, text=True).stdout.strip()
    other = subprocess.Popen([str(Path('fake/claude.exe').resolve()), str(Path('tests/fake').resolve()), '--no-sandbox'], env=dict(os.environ, SENT=str(Path('sent.txt').resolve()))); time.sleep(4)
    done = h.restart_claude(); fine = wait(lambda: any(pc.info(x).exe == 'claude.exe' and pc.pid(x) not in (was, other.pid) for x in pc.all()), 60); time.sleep(3); snap('app_claude')
    alive = subprocess.run(['powershell', '-NoProfile', '-Command', f'[bool](Get-Process -Id {was} -ErrorAction SilentlyContinue)'], capture_output=True, text=True).stdout.strip()
    ok('Restart Claude closes it and opens it again', done and fine and alive == 'False', (where, alive)); ok('and leaves other programs called claude.exe alone', other.poll() is None); other.kill()
    subprocess.run('taskkill /f /im claude.exe', shell=True, capture_output=True); h.close_hands(); time.sleep(2)
    server = subprocess.Popen([srv['command'], *srv['args']], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); ok('the new server is up', wait(h.Named(f'Server {h.VERSION}').exists, 60))
    subprocess.Popen([str(h.HOME / 'Hands.exe')]); ok('Hands.exe opens the app window', wait(lambda: win('Hands') and u.IsWindowVisible(win('Hands')), 60)); time.sleep(4); snap('app_home')
    subprocess.Popen([str(h.HOME / 'Hands.exe')]); time.sleep(8); ok('only one of them', sum(pc.info(x).cls == 'TkTopLevel' and pc.info(x).title == 'Hands' for x in pc.all()) == 1)
    app = win('Hands'); pc.focus(app); time.sleep(.5); ok('it can have the focus', u.GetForegroundWindow() == app, pc.info(u.GetForegroundWindow()))
    # Claude can't touch it, by mouse or keyboard, even with another window in front
    hands = h.Hands(pc, pc.s); l, t, r, b = pc.rect(app); do = lambda **a: hands.run('do', {'actions': [a]})[0]
    at = pc.at(l + 80, t + 200); ok('it knows its own window', at and at.exe == 'hands', at)
    for name, a in (('key', dict(op='key', keys='tab')), ('type', dict(op='type', text='x')), ('scroll', dict(op='scroll', direction='down'))):
        pc.focus(app); time.sleep(.3); tx = do(**a); ok(f'Claude is blocked: {name}', "Hands' own window is blocked" in tx, tx[:200])
    try: hands.guard(at.exe, 'something else'); ok('Claude is blocked: click', False)
    except h.Refused as e: ok('Claude is blocked: click', True, e)
    # by keyboard, like a person: Settings, then "While I talk: On"
    pc.focus(app); time.sleep(.3)
    def keys(*k):
        for x in k: pc.key([], x); time.sleep(.15)
    keys('tab', 'tab', 'enter'); time.sleep(.5); E = lambda t, s: dict(slot=s, text=t, busy=True, at=time.time(), n=1)
    h.post(h.CURSORS, {'music': E('Clicking Play', 1), 'shopping': E('Typing', 2)}); time.sleep(1); snap('app_activity')
    keys(*['tab'] * (len(h.App.PAGES) - 1), 'enter'); ok('activity: Stop next to one job stops that one', wait(lambda: json.loads(h.CONTROL.read_text())['data'] == {'stop': 'music'}, 3), h.CONTROL.read_text())
    h.post(h.CURSORS, {}); time.sleep(1); u.PostMessageW(app, 0x10, 0, 0); time.sleep(2); subprocess.Popen([str(h.HOME / 'Hands.exe')]); wait(lambda: win('Hands'), 30); time.sleep(3); app = win('Hands'); pc.focus(app); time.sleep(.5)
    # My apps: pick a notes app by typing part of its name
    keys('tab', 'tab', 'tab', 'enter'); time.sleep(6); snap('app_mine'); keys(*['tab'] * (len(h.App.PAGES) - 1), 'enter'); time.sleep(1); snap('app_pick'); pc.type('notep'); time.sleep(.5); keys('enter'); time.sleep(1)
    ok('my apps: a pick is saved', h.my_apps() == {'notes': 'Notepad'}, h.settings()); snap('app_picked')
    u.PostMessageW(app, 0x10, 0, 0); time.sleep(2); subprocess.Popen([str(h.HOME / 'Hands.exe')]); wait(lambda: win('Hands'), 30); time.sleep(3); app = win('Hands'); pc.focus(app); time.sleep(.5)
    keys('tab', 'tab', 'tab', 'tab', 'enter'); time.sleep(.5); keys(*['tab'] * (len(h.App.PAGES) - 2 + 3), 'enter'); time.sleep(2.5)   # past the three Talking buttons, to While I talk: On
    ok('settings are saved', h.settings().get('live') is True and h.talking() == 'always', h.settings()); snap('app_settings')
    u.PostMessageW(app, 0x10, 0, 0); time.sleep(2); subprocess.Popen([str(h.HOME / 'Hands.exe')]); wait(lambda: win('Hands'), 30); time.sleep(3); app = win('Hands'); pc.focus(app); time.sleep(.5); keys(*['tab'] * 5, 'enter'); time.sleep(1); snap('app_new')
    # Windows' own list has a working uninstaller
    line = installed(); ok('in the list of installed apps', '--uninstall' in line, line)
    up = Path(subprocess.run([srv['command'], 'python', 'find', '--script', str(h.HOME / 'hands.py')], capture_output=True, text=True).stdout.strip()).parent.parent
    big = h.big_downloads(srv['command']); print('downloads:', big); ok('finds the downloads', up in big and len(big) >= 2, up)
    fake = Path(os.environ['APPDATA']) / 'Claude/Claude Extensions/test.hands'; fake.mkdir(parents=True); (fake / 'manifest.json').write_text('{"name":"hands"}')
    subprocess.Popen(line); ok('the uninstaller opens', wait(lambda: win('Uninstall Hands'), 60)); time.sleep(3); snap('uninstall_ask')
    ok('nothing goes until you say so', h.HOME.exists() and running())
    pc.focus(win('Uninstall Hands')); time.sleep(.5); keys('tab', 'tab', 'enter'); time.sleep(2); snap('uninstall_claude')
    ok('waits for you to take it out of Claude', h.HOME.exists() and running()); (fake / 'manifest.json').unlink(); fake.rmdir()
    t0 = time.time(); link = Path(os.environ['APPDATA']) / 'Microsoft/Windows/Start Menu/Programs/Hands.lnk'
    gone = wait(lambda: not installed(), 300); time.sleep(3); snap('uninstall_done')
    ok('uninstalled', gone and not h.HOME.exists() and not link.exists() and not any(p.exists() for p in big), (f'{time.time()-t0:.0f}s', h.HOME.exists(), link.exists(), [str(p) for p in big if p.exists()]))
    ok('nothing is left running', not running() and not win('Hands') and not win(h.BAR_TITLE), running())
    ok('uv stays', Path(srv['command']).exists())
    time.sleep(5); ok('the folder stays gone', not h.HOME.exists())
except Exception: bad += 1; traceback.print_exc(file=sys.stdout)
print('ALL PASSED' if not bad else f'FAILED {bad}'); sys.stdout.flush(); os._exit(0)

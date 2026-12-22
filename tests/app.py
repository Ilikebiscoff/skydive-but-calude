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
        if f(): return True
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
    h.save_settings(live=False)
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
    keys('tab', 'tab', 'enter'); time.sleep(.5); keys('tab', 'tab', 'tab', 'tab', 'enter'); time.sleep(2.5)
    ok('settings are saved', h.settings().get('live') is True, h.settings()); snap('app_settings')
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

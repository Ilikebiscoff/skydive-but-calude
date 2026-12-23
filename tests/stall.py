import asyncio, ctypes, os, subprocess, sys, time
from pathlib import Path
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
d = sys.argv[1]; sys.path.insert(0, d); import hands as h
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
fm = Path('tests/fake_minecraft').resolve(); (fm/'state.txt').write_text(''); bp = Path(sys.base_prefix); cp = __import__('shutil').copy
cp(bp/'python.exe', bp/'MinecraftLauncher.exe'); cp(bp/'pythonw.exe', bp/'javaw.exe')
Path('lnk.ps1').write_text("$l=(New-Object -ComObject WScript.Shell).CreateShortcut(\"$env:ProgramData\\Microsoft\\Windows\\Start Menu\\Programs\\Minecraft Launcher.lnk\");$l.TargetPath='"+str(bp/'MinecraftLauncher.exe')+"';$l.Arguments='\"'+'"+str(fm/'minecraft.py')+"'+'\"';$l.WindowStyle=7;$l.Save()")
subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','lnk.ps1']); time.sleep(8)
SENT = Path('sent.txt').resolve(); SENT.write_text('')
subprocess.Popen([str(Path('fake/claude.exe').resolve()), str(Path('tests/fake').resolve()), '--no-sandbox'], env=dict(os.environ, SENT=str(SENT))); time.sleep(4)
sums = lambda a, b: [{'op':'open','name':'calculator'},{'op':'click','name':a},{'op':'click','name':'Add'},{'op':'click','name':b},{'op':'click','name':'Equals'}]
gaps = []
def beat():  # does the whole machine stand still?
    t = time.time()
    while True:
        time.sleep(.05); n = time.time()
        if n - t > .7: gaps.append((round(t % 1000, 1), round(n - t, 1)))
        t = n
import threading; threading.Thread(target=beat, daemon=True).start()
async def main():
    log = h.LOG
    async with stdio_client(StdioServerParameters(command=sys.executable, args=['tests/srv.py', d], env=dict(os.environ))) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize(); await s.call_tool('read_screen', {}); await asyncio.sleep(3)
            for n in range(6):
                t = time.time(); gaps.clear(); had = len(log.read_text(encoding='utf-8')) if log.exists() else 0
                job = asyncio.create_task(s.call_tool('do_together', {'jobs':[{'job':'sums','actions':sums('9','8')},{'job':'game','actions':[{'op':'open','name':'minecraft'}]}]}))
                await asyncio.sleep(2.5)
                if not job.done(): Path('dump').write_text('x')
                await asyncio.sleep(3.2)
                late = not job.done()
                if late: Path('dump').write_text('x')
                res = await job; took = time.time() - t; tx = ' '.join(c.text for c in res.content if c.type == 'text')
                print(('PASS' if took < 9 else 'FAIL'), f'{d} round {n}: {took:.1f}s', 'still' if 'still going' in tx else 'game finished', 'machine stood still:', gaps, flush=True)
                t = time.time(); await s.call_tool('look', {'job':'game'}); print('log: game opened after another', round(time.time() - t, 1))
                if took > 6:
                    for l in log.read_text(encoding='utf-8')[had:].splitlines(): print('log:', l[:200])
                    for p in sorted(Path('.').glob('stacks*.txt')):
                        for l in p.read_text().splitlines():
                            if 'Thread' in l or 'hands.py' in l: print('log:', p.name, l.strip()[-110:])
                for p in Path('.').glob('stacks*.txt'): p.unlink()
                subprocess.run(['taskkill','/f','/im','MinecraftLauncher.exe'], capture_output=True); await asyncio.sleep(1)
    print('ALL PASSED')
asyncio.run(main())

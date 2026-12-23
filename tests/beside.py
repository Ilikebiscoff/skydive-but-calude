"""Does an agent get on with things while a task without one is only waiting? On Windows, with the real server:
python tests/beside.py [folder with hands.py]. Notepad waits 5 seconds and then types; Calculator is worked meanwhile."""
import asyncio, ctypes, os, subprocess, sys, time
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
where = sys.argv[1] if len(sys.argv) > 1 else 'src'; sys.path.insert(0, where); import hands as h
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
bad = 0
def ok(name, good, extra=''):
    global bad; bad += not good; print('PASS' if good else 'FAIL', name, str(extra)[:600], flush=True)
async def main():
    f = Path('beside.txt').resolve(); f.write_text(''); subprocess.Popen(['notepad.exe', str(f)]); await asyncio.sleep(3)
    async with stdio_client(StdioServerParameters(command=sys.executable, args=[where + '/hands.py', '--mcp'], env=dict(os.environ))) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            async def do(*a, **k):
                t = time.time(); res = await asyncio.wait_for(s.call_tool('do', {'actions': list(a), **k}), 45)
                return ' '.join(c.text for c in res.content if c.type == 'text'), time.time() - t
            sums = lambda a, b: [{'op': 'open', 'name': 'calculator'}, {'op': 'click', 'names': [a, 'Add', b, 'Equals']}]
            await do({'op': 'open', 'name': 'notepad'}); await asyncio.sleep(4)
            for n, (a, b) in enumerate((('9', '8'), ('4', '3'))):
                f.write_text(''); t = time.time()
                job = asyncio.create_task(do({'op': 'open', 'name': 'notepad'}, {'op': 'wait', 'seconds': 5, 'exact': True}, {'op': 'key', 'keys': 'ctrl+a'}, {'op': 'type', 'text': f'only here {n}'}, {'op': 'key', 'keys': 'ctrl+s'}))
                await asyncio.sleep(1.2); tx, d = await do(*sums(a, b), job='sums')
                ok('the agent does its sums while the other task waits', d < 4 and not job.done() and f"'{int(a) + int(b)}'" in tx, f'{d:.1f}s {tx[:200]}')
                tx, _ = await job; took = time.time() - t; await asyncio.sleep(.5)
                ok('and that task still types in its own window, on time', f.read_text() == f'only here {n}' and took < 9, f'{took:.1f}s {f.read_text()!r} {tx[:200]}')
            job = asyncio.create_task(do({'op': 'open', 'name': 'notepad'}, {'op': 'wait', 'seconds': 6, 'exact': True}, {'op': 'type', 'text': 'NO'}))
            await asyncio.sleep(1); two = asyncio.create_task(do({'op': 'wait', 'seconds': 6, 'exact': True}, {'op': 'click', 'name': '7'}, job='sums')); await asyncio.sleep(.7)
            t = time.time(); h.post(h.CONTROL, 'stop'); out = [(await job)[0], (await two)[0]]
            ok('Stop ends both', time.time() - t < 2 and all('Stopped' in x for x in out), [x[:90] for x in out]); h.post(h.CONTROL, 'quit')
    print('ALL PASSED' if not bad else f'FAILED {bad}')
asyncio.run(main())

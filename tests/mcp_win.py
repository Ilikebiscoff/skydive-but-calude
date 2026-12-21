"""Starts Hands exactly the way the Claude app would, from its settings file, and uses it."""
import asyncio, json, os, subprocess, sys, time, traceback
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
cfg = json.loads((Path(os.environ['APPDATA']) / 'Claude/claude_desktop_config.json').read_text())
srv = cfg['mcpServers']['hands']; print('config:', srv, 'kept:', list(cfg['mcpServers']))
out = Path('results'); out.mkdir(exist_ok=True); bad = 0
async def main():
    global bad
    t = time.time()
    async with stdio_client(StdioServerParameters(command=srv['command'], args=srv['args'])) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize(); print(f'started in {time.time()-t:.1f}s; instructions: {bool(init.instructions)}')
            print('tools:', [x.name for x in (await s.list_tools()).tools])
            async def call(name, args, want=None):
                global bad
                t = time.time(); res = await s.call_tool(name, args)
                text = ' '.join(c.text for c in res.content if c.type == 'text')
                ok = (want is None or want in text) and not res.isError
                bad += not ok
                print(f"{'PASS' if ok else 'FAIL'} {name} {json.dumps(args)[:90]} ({time.time()-t:.2f}s)\n  {text[:600]}")
                for c in res.content:
                    if c.type == 'image': (out / 'mcp_look.jpg').write_bytes(__import__('base64').b64decode(c.data))
            f = Path('m.txt').resolve(); f.write_text('')
            subprocess.Popen(['notepad.exe', str(f)]); await asyncio.sleep(3)
            await call('read_screen', {}, 'Notepad')
            await call('do', {'actions': [{'op': 'type', 'text': 'hello from claude'}, {'op': 'key', 'keys': 'ctrl+s'}]}, 'pressed ctrl+s')
            await asyncio.sleep(1); got = f.read_text(); print('saved:', repr(got)); bad += got != 'hello from claude'
            await call('do', {'actions': [{'op': 'open', 'name': 'calculator'}, {'op': 'click', 'name': '7'}, {'op': 'click', 'name': 'Add'}, {'op': 'click', 'name': '8'}, {'op': 'click', 'name': 'Equals'}]}, 'clicked Equals')
            await call('read_screen', {}, '15')
            await call('look', {}, 'Screenshot')
            await call('use_screen', {'number': 1}, 'Now using screen 1')
            await call('use_screen', {'number': 0}, 'all screens')
            subprocess.Popen(['cmd.exe', '/k', 'title Hands test'], creationflags=0x10); await asyncio.sleep(2.5)
            await call('do', {'actions': [{'op': 'type', 'text': 'dir'}]}, 'blocked')
try: asyncio.run(asyncio.wait_for(main(), 400))
except Exception: bad += 1; traceback.print_exc()
print('ALL PASSED' if not bad else f'FAILED {bad}'); sys.stdout.flush(); os._exit(1 if bad else 0)

"""Trial runs by hand (never on main): tool calls arrive on the trial-in branch, answers go to trial-out."""
import asyncio, base64, ctypes, json, os, subprocess, sys, time
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace'); ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
sys.path.insert(0,'src'); import hands as h, mss, mss.tools
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
O=Path('../out').resolve(); git=lambda *a,cwd='.': subprocess.run(['git',*a],cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace').stdout
async def main():
    async with stdio_client(StdioServerParameters(command=sys.executable,args=['src/hands.py','--mcp'],env=dict(os.environ))) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize(); n=0; end=time.time()+45*60
            def save(k,text):
                for x in ('hands.log','frozen.log'):
                    p=h.HOME/x; p.exists() and (O/x).write_bytes(p.read_bytes())
                p=Path('tests/fake_minecraft/state.txt'); (O/'state.txt').write_text(p.read_text() if p.exists() else '-')
                with mss.mss() as m: g=m.grab(m.monitors[1]); mss.tools.to_png(g.rgb,g.size,output=str(O/'screen.png'))
                (O/'out.txt').write_text(text,encoding='utf-8'); (O/'n').write_text(str(k)); git('add','-A',cwd=O); git('commit','-qm',str(k),cwd=O); print(git('push','-qf','origin','HEAD:trial-out',cwd=O))
            async def one(c,t0):
                a=time.time()-t0
                try: res=await asyncio.wait_for(s.call_tool(c['tool'],c.get('args',{})),120)
                except Exception as e: return f"## {c['tool']} {a:.1f}-{time.time()-t0:.1f}s {type(e).__name__} {e}"
                for i,x in enumerate(y for y in res.content if y.type=='image'): (O/f"look_{c.get('args',{}).get('job','x')}.jpg").write_bytes(base64.b64decode(x.data))
                return f"## {c['tool']} {json.dumps(c.get('args',{}))[:200]} {a:.1f}-{time.time()-t0:.1f}s\n"+'\n'.join(x.text for x in res.content if x.type=='text')
            save(0,'ready\n'+'\n'.join(x.name for x in (await s.list_tools()).tools))
            while time.time()<end:
                await asyncio.sleep(1.5)
                git('fetch','-q','--depth','1','origin','+trial-in:refs/remotes/origin/trial-in'); t=git('show','origin/trial-in:in.json')
                try: q=json.loads(t)
                except ValueError: continue
                if q['n']<=n: continue
                n=q['n']; t0=time.time()
                if q.get('quit'): save(n,'bye'); return
                save(n,'\n\n'.join(await asyncio.gather(*(one(c,t0) for c in q['calls']))))
asyncio.run(main()); os._exit(0)

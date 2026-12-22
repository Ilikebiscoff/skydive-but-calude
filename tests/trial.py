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
            await s.initialize()
            def save(k,text):
                for x in ('hands.log','frozen.log'):
                    p=h.HOME/x; p.exists() and (O/x).write_bytes(p.read_bytes())
                p=Path('tests/fake_minecraft/state.txt'); (O/'state.txt').write_text(p.read_text() if p.exists() else '-')
                with mss.mss() as m: g=m.grab(m.monitors[1]); mss.tools.to_png(g.rgb,g.size,output=str(O/'screen.png'))
                (O/'out.txt').write_text(text,encoding='utf-8'); (O/'n').write_text(str(k)); (O/'run').write_text(RUN); git('add','-A',cwd=O); git('commit','-qm',str(k),cwd=O); print(git('push','-qf','origin','HEAD:trial-out',cwd=O))
            async def one(c,t0):
                await asyncio.sleep(c.get('after',0)); a=time.time()-t0; tool,args=c['tool'],c.get('args',{})
                try:
                    if tool[0]=='_': return f"## {tool} {a:.1f}s "+str(await asyncio.to_thread(extra,tool,args))
                    res=await asyncio.wait_for(s.call_tool(tool,args),150)
                except Exception as e: return f"## {tool} {a:.1f}-{time.time()-t0:.1f}s {type(e).__name__} {e}"
                out,k=[f"## {tool} {json.dumps(args)[:300]} {a:.1f}-{time.time()-t0:.1f}s"],0
                for x in res.content:
                    if x.type=='text': out.append(x.text)
                    else: k+=1; f=f"look_{c.get('tag',args.get('job','x'))}_{k}.jpg"; (O/f).write_bytes(base64.b64decode(x.data)); out.append(f'[picture {f}]')
                return '\n'.join(out)
            save(0,'ready '+time.strftime('%H:%M:%S')+'\n'+'\n'.join(x.name for x in (await s.list_tools()).tools)) if not DONE[0] else save(DONE[0],'restarted\n'+DONE[1])
            n=DONE[0]
            while time.time()<END:
                await asyncio.sleep(1)
                git('fetch','-q','--depth','1','origin','+trial-in:refs/remotes/origin/trial-in'); t=git('show','origin/trial-in:in.json')
                try: q=json.loads(t)
                except ValueError: continue
                if q['n']<=n or q.get('run')!=RUN: continue
                n=q['n']; t0=time.time()
                if q.get('quit'): save(n,'bye'); os._exit(0)
                if q['calls'][0]['tool']=='_restart':
                    git('fetch','-q','--depth','1','origin','+trial:refs/remotes/origin/trial'); git('checkout','-q','origin/trial','--','src','tests'); DONE[:]=[n,git('log','-1','--format=%h %s','origin/trial')]; return
                for f in O.glob('look_*'): f.unlink()
                save(n,'\n\n'.join(await asyncio.gather(*(one(c,t0) for c in q['calls']))))
def extra(tool,a):
    """Things the person at the PC does: press Stop, answer a question, look at the whole screen, run something."""
    u=ctypes.windll.user32
    if tool=='_stop': h.post(h.CONTROL,'stop'); return 'pressed Stop'
    if tool=='_answer':
        end=time.time()+a.get('within',60); get=ctypes.create_unicode_buffer(500)
        while time.time()<end:
            w=u.FindWindowW('#32770','Hands')
            if w:
                time.sleep(1); u.GetDlgItemTextW(w,0xFFFF,get,500); u.PostMessageW(w,0x111,6 if a.get('yes') else 7,0); return f"asked {get.value!r}, answered {'yes' if a.get('yes') else 'no'}"
            time.sleep(.1)
        return 'nothing was asked'
    if tool=='_shell': r=subprocess.run(a['cmd'],shell=True,capture_output=True,text=True,errors='replace',timeout=240); return r.stdout+r.stderr
    if tool=='_options': Path('tests/fake_minecraft/options.txt').write_text(a['text']); return 'ok'
    if tool=='_snap':
        with mss.mss() as m: g=m.grab(m.monitors[1]); mss.tools.to_png(g.rgb,g.size,output=str(O/f"look_{a.get('name','snap')}.png")); return 'taken'
class DM(ctypes.Structure): _fields_=[('n',ctypes.c_wchar*32),('v',ctypes.c_ushort*4),('f',ctypes.c_ulong),('x',ctypes.c_long*4),('c',ctypes.c_short*5),('fn',ctypes.c_wchar*32),('lp',ctypes.c_ushort),('b',ctypes.c_ulong),('w',ctypes.c_ulong),('h',ctypes.c_ulong),('r',ctypes.c_ulong*10)]
d=DM(); d.v[2]=ctypes.sizeof(DM); d.f=0x180000; d.w,d.h=1920,1080; print('resolution',ctypes.windll.user32.ChangeDisplaySettingsW(ctypes.byref(d),1))
RUN=os.environ.get('GITHUB_RUN_ID'); END=time.time()+52*60; DONE=[0,'']
while time.time()<END: asyncio.run(main())
os._exit(0)

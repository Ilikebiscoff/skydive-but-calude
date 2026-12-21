import asyncio, base64, ctypes, json, os, subprocess, sys, time, traceback
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
sys.path.insert(0,'.'); import hands as h
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
R=Path('results').resolve(); SENT=Path('sent.txt').resolve(); SENT.write_text(''); bad=0
cfg=json.loads((Path(os.environ['APPDATA'])/'Claude/claude_desktop_config.json').read_text()); srv=cfg['mcpServers']['hands']
print('kept other settings:', cfg.get('keep'), list(cfg['mcpServers']))
def ok(name, good, extra=''):
    global bad; bad+=not good; print(('PASS ' if good else 'FAIL ')+name, str(extra)[:900], flush=True)
async def main():
    pc=h.PC(h.Shared()); u=pc.u; bar=lambda:u.FindWindowW('TkTopLevel',h.BAR_TITLE)
    async def wait(f,s=10):
        e=time.time()+s
        while time.time()<e:
            if f(): return True
            await asyncio.sleep(.1)
        return False
    def shot(n):
        img,_,_=pc.shot(); img.save(R/n)
    t=time.time()
    async with stdio_client(StdioServerParameters(command=srv['command'],args=srv['args'],env=dict(os.environ))) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize(); print(f'server up in {time.time()-t:.1f}s')
            ok('tools',[x.name for x in (await s.list_tools()).tools]==['read_screen','do','look','show','use_screen'])
            async def call(n,a={}):
                t=time.time(); res=await asyncio.wait_for(s.call_tool(n,a),45); tx=' '.join(c.text for c in res.content if c.type=='text')
                return tx, time.time()-t, [c for c in res.content if c.type=='image']
            do=lambda *a: call('do',{'actions':list(a)})
            ok('bar opens by itself', await wait(lambda: bar() and u.IsWindowVisible(bar()),30), pc.rect(bar()) if bar() else '')
            f=Path('m.txt').resolve(); f.write_text(''); subprocess.Popen(['notepad.exe',str(f)]); await asyncio.sleep(3)
            env=dict(os.environ,SENT=str(SENT)); subprocess.Popen([str(Path('fake/claude.exe').resolve()),str(Path('tests/fake').resolve()),'--no-sandbox'],env=env)
            ok('stand-in Claude opens', await wait(lambda: h.claude_window(pc),20)); await asyncio.sleep(2)
            tx,d,_=await call('read_screen'); ok('sees Notepad behind Claude','notepad.exe' in tx,f'{d:.2f}s {tx[:200]}')
            tx,d,_=await do({'op':'type','text':'milk, eggs £2 – café 🎉'},{'op':'key','keys':'ctrl+s'}); await asyncio.sleep(1)
            ok('types and saves',f.read_text(encoding='utf-8',errors='replace')=='milk, eggs £2 – café 🎉',f'{d:.2f}s {tx[:200]}')
            # type in the bar -> goes to Claude
            def bar_type(text):
                l,t,r_,b=pc.rect(bar()); pc.mouse(l+(r_-l)*0.35,b-(b-t)*0.27,'left',False,False,None); time.sleep(.3); pc.type(text); time.sleep(.1); pc.key([],'enter')
            bar_type('open spotify and play jazz'); g=await wait(lambda: 'open spotify and play jazz\n' in SENT.read_text(),12); shot('sent.png')
            ok('bar sends to Claude',g,repr(SENT.read_text()))
            # sending while Claude is working must not mix the text up
            f.write_text(''); await do({'op':'open','name':'notepad'})
            job=asyncio.create_task(do({'op':'wait','seconds':1.5},{'op':'key','keys':'ctrl+a'},{'op':'type','text':'A'*300},{'op':'key','keys':'ctrl+s'}))
            await asyncio.sleep(.3); bar_type('second message'); tx,d,_=await job; g=await wait(lambda:'second message\n' in SENT.read_text(),15); await asyncio.sleep(.5)
            ok('no mixing while busy', g and f.read_text()=='A'*300, (tx[:200],SENT.read_text(),f.read_text()[:40]))
            # stop button
            job=asyncio.create_task(do({'op':'wait','seconds':5},{'op':'type','text':'NO'})); await asyncio.sleep(.5); bar_type('stop'); tx,d,_=await job
            ok('stop works','Stopped' in tx and d<3,f'{d:.1f}s {tx}'); bar_type('carry on'); await wait(lambda:'carry on' in SENT.read_text()); tx,_,_=await do({'op':'wait','seconds':.1})
            ok('new request clears stop','Stopped' not in tx,tx[:80])
            # cancel from Claude
            try: await asyncio.wait_for(do({'op':'wait','seconds':5}),.8)
            except asyncio.TimeoutError: pass
            tx,d,_=await do({'op':'wait','seconds':.1}); ok('recovers after cancel','Stopped' not in tx,f'{d:.1f}s {tx[:60]}')
            tx,d,_=await do({'op':'open','name':'calculator'},{'op':'click','name':'7'},{'op':'click','name':'Add'},{'op':'click','name':'8'},{'op':'click','name':'Equals'}); tx2,_,_=await call('read_screen'); ok('calculator','15' in tx2,f'{d:.2f}s '+tx[:200])
            # bar in the way
            i=next(i for i in pc.scan(pc.target().hwnd) if i.name=='7'); u.SetWindowPos(bar(),None,i.rect[0]-60,i.rect[1]-20,0,0,0x15); before=pc.rect(bar()); tx,_,_=await do({'op':'click','name':'7'}); ok('bar moves out of the way','clicked 7' in tx and pc.rect(bar())!=before and 'Calc' in tx,(before,pc.rect(bar()),tx[:150]))
            tx,d,_=await call('show',{'marks':[{'name':'8','label':'Press this','shape':'arrow'},{'name':'Equals','label':'Then this'}],'seconds':4}); await asyncio.sleep(1); ok('show','Showing 2' in tx,tx)
            ok('drawings are click-through',(pc.at(*i.centre) or h.Item('')).name=='7')
            tx,d,im=await call('look'); (R/'look.jpg').write_bytes(base64.b64decode(im[0].data)); ok('look',bool(im),f'{d:.2f}s')
            tx,_,_=await do({'op':'url','url':'https://example.com'},{'op':'wait','name':'Example Domain','seconds':15}); ok('browser','found Example Domain' in tx,tx[:200])
            subprocess.Popen(['cmd.exe','/k','title Hands test'],creationflags=0x10); await asyncio.sleep(3); tx,_,_=await do({'op':'type','text':'dir'}); ok('terminal blocked','blocked' in tx,tx[:100])
            subprocess.run('taskkill /f /fi "WINDOWTITLE eq Hands test*"',shell=True,capture_output=True)
            hw=h.claude_window(pc); u.ShowWindow(hw,6); await asyncio.sleep(1); print('minimised ->',h.claude_window(pc))
            u.ShowWindow(hw,9)
            tx,_,_=await call('use_screen',{'number':1}); ok('use_screen','Now using screen 1' in tx); await call('use_screen',{'number':0})
    t=time.time(); ok('bar closes after Claude',await wait(lambda: not bar(),40),f'{time.time()-t:.0f}s')
async def guard(): await asyncio.wait_for(main(),300)
try: asyncio.run(guard())
except BaseException: bad+=1; traceback.print_exc(file=sys.stdout)
try:  # what the bar and drawings look like
    h.Ears.start=lambda s:None; h.Bar.native=staticmethod(lambda *a,**k:None); b=h.Bar(); b.alone=-99
    b.s.ui.put(('voice','graphics card')); b.root.after(800,lambda:b.draw([('arrow',(500,300,560,330),'Press this'),('box',(200,200,330,240),'Then this')],9))
    def snap():
        import mss,mss.tools
        with mss.MSS() as m: g=m.grab(m.monitors[1]); mss.tools.to_png(g.rgb,g.size,output=str(R/'bar.png'))
        b.root.destroy()
    b.root.after(2000,snap); b.root.mainloop()
except Exception: bad+=1; traceback.print_exc(file=sys.stdout)
try:  # speech
    ps="Add-Type -AssemblyName System.Speech;$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;$f=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono);$s.SetOutputToWaveFile((Join-Path (Get-Location) 's.wav'),$f);$s.Speak('Open Spotify, and play some jazz. Then turn the volume down a little bit.');$s.Dispose()"
    subprocess.run(['powershell','-NoProfile','-Command',ps],check=True); import numpy as np, wave
    w=wave.open('s.wav'); a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype('float32')/32768; e=h.Ears(h.Shared()); t=time.time(); e.load(); print(f'speech model load {time.time()-t:.1f}s')
    out=[]; c=h.Chopper(lambda x: out.append(e.transcribe(x)),lambda o:0); a=np.concatenate([np.zeros(16000,'float32'),a,np.zeros(16000,'float32')])
    for i in range(0,len(a)-480,480): c.feed(a[i:i+480])
    ok('speech','jazz' in ' '.join(out).lower(),out)
except Exception: bad+=1; traceback.print_exc(file=sys.stdout)
print('ALL PASSED' if not bad else f'FAILED {bad}'); sys.stdout.flush(); os._exit(0)

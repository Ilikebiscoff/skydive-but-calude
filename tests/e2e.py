import asyncio, base64, ctypes, json, os, subprocess, sys, time, traceback
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
sys.path.insert(0,'src'); import hands as h
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
R=Path('results').resolve(); SENT=Path('sent.txt').resolve(); SENT.write_text(''); bad=0; NOTES=Path(str(SENT)+'.notes'); NOTES.write_text('')  # what the stand-in app queued, and whose Send now was pressed
import zipfile; srv=json.loads(zipfile.ZipFile(h.EXTENSION).read('manifest.json'))['server']['mcp_config']; print(srv)
def ok(name, good, extra=''):
    global bad; bad+=not good; print(('PASS ' if good else 'FAIL ')+name, str(extra)[:900], flush=True)
STILL=[]
def beat():   # if a check is late, was it Hands, or did the whole test machine stand still?
    t=time.time()
    while True:
        time.sleep(.05); n=time.time()
        if n-t>.7: STILL.append((round(t),round(n-t,1)))
        t=n
__import__('threading').Thread(target=beat,daemon=True).start()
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
            ok('tools',[x.name for x in (await s.list_tools()).tools]==['read_screen','do','do_together','look','show','pointed_at','use_screen'])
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
                h.post(h.OPEN,True); e=time.time()+5
                while u.GetForegroundWindow()!=bar() and time.time()<e: time.sleep(.05)
                if u.GetForegroundWindow()!=bar(): print('  pop-up has no focus:',pc.info(u.GetForegroundWindow()))
                time.sleep(.15); pc.type(text); time.sleep(.1); pc.key([],'enter')
            bar_type('open spotify and play jazz'); g=await wait(lambda: h.ASK+'open spotify and play jazz\n' in SENT.read_text(),12); shot('sent.png')
            ok('bar sends to Claude',g,repr(SENT.read_text())); await asyncio.sleep(.6); ok('your window gets the focus back',pc.info(u.GetForegroundWindow()).exe=='notepad.exe',pc.info(u.GetForegroundWindow()))
            # sending while Claude is working must not mix the text up
            f.write_text(''); await do({'op':'open','name':'notepad'})
            job=asyncio.create_task(do({'op':'wait','seconds':1.5,'exact':True},{'op':'key','keys':'ctrl+a'},{'op':'type','text':'A'*300},{'op':'key','keys':'ctrl+s'}))
            await asyncio.sleep(.3); bar_type('second message'); tx,d,_=await job; g=await wait(lambda:'second message\n' in SENT.read_text(),15); await asyncio.sleep(.5)
            ok('no mixing while busy', g and f.read_text()=='A'*300, (tx[:200],SENT.read_text(),f.read_text()[:40]))
            # stop button
            job=asyncio.create_task(do({'op':'wait','seconds':5,'exact':True},{'op':'type','text':'NO'})); await asyncio.sleep(.5); bar_type('stop'); tx,d,_=await job
            ok('stop works','Stopped' in tx and d<3,f'{d:.1f}s {tx}'); bar_type('carry on'); await wait(lambda:'carry on' in SENT.read_text()); tx,_,_=await do({'op':'wait','seconds':.1,'exact':True})
            ok('new request clears stop','Stopped' not in tx,tx[:80])
            # cancel from Claude
            try: await asyncio.wait_for(do({'op':'wait','seconds':5,'exact':True}),.8)
            except asyncio.TimeoutError: pass
            tx,d,_=await do({'op':'wait','seconds':.1,'exact':True}); ok('recovers after cancel','Stopped' not in tx,f'{d:.1f}s {tx[:60]}')
            # a new message while Claude is working: sent now, and what it was doing carries on even if the app drops the call
            import mcp.types as mt
            async def drop(rid,job):
                await s.send_notification(mt.ClientNotification(mt.CancelledNotification(method='notifications/cancelled',params=mt.CancelledNotificationParams(requestId=rid))))
                try: return (await job)[0]
                except Exception as e: return f'{type(e).__name__}: {e}'
            f.write_text(''); await do({'op':'open','name':'notepad'}); await asyncio.sleep(4.5); bar_type('do the first thing slowly'); await wait(lambda:'first thing slowly\n' in SENT.read_text(),12); await asyncio.sleep(.5)
            rid=s._request_id; job=asyncio.create_task(do({'op':'wait','seconds':5,'exact':True},{'op':'key','keys':'ctrl+a'},{'op':'type','text':'kept going'},{'op':'key','keys':'ctrl+s'})); await asyncio.sleep(.5); t=time.time(); bar_type('and another thing')
            g=await wait(lambda: f'now {h.ASK}and another thing' in NOTES.read_text(),9); d=time.time()-t; ok('send now: straight away, in the middle of a tool call',g and d<4.5 and 'and another thing\n' in SENT.read_text() and f.read_text()=='',f'{d:.1f}s {NOTES.read_text()!r}')
            print('  the dropped call:',(await drop(rid,job))[:100]); await asyncio.sleep(.3); ok('send now: your window keeps the focus',pc.info(u.GetForegroundWindow()).exe=='notepad.exe',pc.info(u.GetForegroundWindow()))
            tx,_,_=await call('read_screen'); ok('send now: the first thing carries on, and Claude is told',f.read_text()=='kept going' and 'carried on' in tx and 'has ended: Done:' in tx,(f.read_text(),tx[:300]))
            bar_type('do some more slowly'); await wait(lambda:'some more slowly\n' in SENT.read_text(),12); await asyncio.sleep(.7); bar_type('set a timer for 5 minutes'); g=await wait(lambda:'for 5 minutes\n' in SENT.read_text(),12)
            ok('something separate, while Claude is busy, asks for another agent',h.ASK+h.ALONGSIDE+'set a timer for 5 minutes\n' in SENT.read_text() and SENT.read_text().count(h.ALONGSIDE)==1,SENT.read_text()[-300:]); await asyncio.sleep(1)
            ok('send now: only ever that button','wrong' not in NOTES.read_text() and 'Send now: pressed 1 of 1' in h.LOG.read_text(encoding='utf-8'),[l for l in h.LOG.read_text(encoding='utf-8').splitlines() if 'Send now' in l][-3:])
            await asyncio.sleep(h.CUT_IN); rid=s._request_id; job=asyncio.create_task(do({'op':'wait','seconds':2,'exact':True},{'op':'type','text':'NO'},{'op':'key','keys':'ctrl+s'})); await asyncio.sleep(.6); await drop(rid,job); await asyncio.sleep(2.5); ok('send now: without a new message, dropping a call still stops it','NO' not in f.read_text(),f.read_text())
            tx,d,_=await do({'op':'open','name':'calculator'},{'op':'click','name':'7'},{'op':'click','name':'Add'},{'op':'click','name':'8'},{'op':'click','name':'Equals'}); tx2,_,_=await call('read_screen'); ok('calculator','15' in tx2,f'{d:.2f}s '+tx[:200])
            tx,d,_=await do({'op':'click','names':['9','Add','8','Equals']}); tx2,_,_=await call('read_screen',{'find':'17'}); ok('a run of clicks in one go','17' in tx2.split('Window')[-1] and 'clicked Equals' in tx and 'Button' not in tx2,f'{d:.2f}s {tx[:80]} {tx2[:200]}')
            c_=pc.target().hwnd; r_=pc.rect(c_); u.SetWindowPos(c_,None,r_[0]+60,r_[1]+40,0,0,0x15); await do({'op':'click','names':['6','Add','7','Equals']}); tx2,_,_=await call('read_screen',{'find':'13'}); ok('clicks where things are after the window moves','13' in tx2 and 'Nothing with' not in tx2,tx2[:200]); u.SetWindowPos(c_,None,r_[0],r_[1],0,0,0x15)
            size=lambda im:__import__('PIL.Image').Image.open(__import__('io').BytesIO(base64.b64decode(im[0].data))).size
            _,_,i1=await call('look'); _,_,i2=await call('look',{'whole':True}); (R/'look_window.jpg').write_bytes(base64.b64decode(i1[0].data)); ok('look: just the window',size(i1)[0]<size(i2)[0],(size(i1),size(i2)))
            # bar in the way
            u.ShowWindow(bar(),4); i=next(i for i in pc.scan(pc.target().hwnd) if i.name=='7'); u.SetWindowPos(bar(),None,i.rect[0]-60,i.rect[1]-20,0,0,0x15); before=pc.rect(bar()); tx,_,_=await do({'op':'click','name':'7'}); ok('bar moves out of the way','clicked 7' in tx and pc.rect(bar())!=before and 'Calc' in tx,(before,pc.rect(bar()),tx[:150]))
            tx,d,_=await call('show',{'marks':[{'name':'8','label':'Press this','shape':'arrow'},{'name':'Equals','label':'Then this'}],'seconds':4}); await asyncio.sleep(1); ok('show','Showing 2' in tx,tx)
            ok('drawings are click-through',(pc.at(*i.centre) or h.Item('')).name=='7')
            tx,d,im=await call('look'); (R/'look.jpg').write_bytes(base64.b64decode(im[0].data)); ok('look',bool(im),f'{d:.2f}s')
            tx,_,_=await do({'op':'url','url':'https://example.com'},{'op':'wait','name':'Example Domain','seconds':15}); ok('browser','found Example Domain' in tx,tx[:200])
            # My apps: each kind of thing opens what was picked, and websites use the picked browser
            print('  browsers:',h.browsers(),'default:',pc.browser()); h.save_settings(apps={'notes':'Calculator'}); subprocess.run('taskkill /f /im win32calc.exe',shell=True,capture_output=True); await asyncio.sleep(1)
            tx,_,_=await do({'op':'open','name':'my notes app'}); ok('my apps: opens the picked app','their app for notes' in tx and 'calc' in pc.info(pc.target().hwnd).exe,tx[:200])
            for b_,x_ in h.browsers().items():
                h.save_settings(apps={'browser':b_}); tx,d,_=await do({'op':'url','url':'https://example.com/?'+b_[:4]},{'op':'wait','name':'Example Domain','seconds':15}); f_=pc.info(pc.target().hwnd).exe; ok(f'my apps: websites open in {b_}',f_==Path(x_).name.lower() and 'found Example Domain' in tx,(f'{d:.1f}s',f_,tx[:300])); shot(f'browser_{b_[:4].strip()}.png')
                subprocess.run(f'taskkill /f /im "{Path(x_).name}"',shell=True,capture_output=True); await asyncio.sleep(1)
            h.save_settings(apps={}); subprocess.run('taskkill /f /im win32calc.exe',shell=True,capture_output=True)
            subprocess.Popen(['cmd.exe','/k','title Hands test'],creationflags=0x10); await asyncio.sleep(3); tx,_,_=await do({'op':'type','text':'dir'}); ok('terminal blocked','blocked' in tx,tx[:100])
            subprocess.run('taskkill /f /fi "WINDOWTITLE eq Hands test*"',shell=True,capture_output=True)
            hw=h.claude_window(pc); u.ShowWindow(hw,6); await asyncio.sleep(1); print('minimised ->',h.claude_window(pc))
            u.ShowWindow(hw,9)
            tx,_,_=await call('use_screen',{'number':1}); ok('use_screen','Now using screen 1' in tx); await call('use_screen',{'number':0})
            # ---- point and say "this"
            subprocess.run('taskkill /f /im win32calc.exe',shell=True,capture_output=True); await do({'op':'open','name':'calculator'}); calc=pc.target().hwnd; nine=next(i for i in pc.scan(calc) if i.name=='9'); pc.mouse(*nine.centre,'none',False,False,None); await asyncio.sleep(.3)
            bar_type("what's this"); g=await wait(lambda: "what's this (pointing)" in SENT.read_text(),12); tx,d,im=await call('pointed_at'); im and (R/'pointing.jpg').write_bytes(base64.b64decode(im[0].data)); ok('pointing: knows what the mouse was on',g and 'Button 9,' in tx and 'Calculator' in tx and bool(im),(tx,SENT.read_text()[-60:]))
            tx,_,_=await do({'op':'click','id':h.FIRST_POINT}); tx2,_,_=await call('read_screen'); ok('pointing: can click it',"'9'" in tx2 and 'clicked 9' in tx,tx[:200])
            u.SetWindowPos(calc,None,300,300,0,0,0x15); tx,_,_=await do({'op':'click','id':h.FIRST_POINT}); ok("pointing: won't click if it has moved",'Stopped at click' in tx,tx[:200])
            bar_type('play some music'); await wait(lambda: 'play some music\n' in SENT.read_text(),12); tx,_,_=await call('pointed_at'); ok('pointing: only when you say so',"weren't pointing" in tx and 'music (pointing)' not in SENT.read_text(),tx[:100])
            # ---- learning what a button opens, to plan ahead next time
            subprocess.run('taskkill /f /im notepad.exe',shell=True,capture_output=True); await asyncio.sleep(1); h.LEARNED.unlink(missing_ok=True)
            tx,_,_=await do({'op':'open','name':'notepad'},{'op':'type','text':'my private words'}); one=await do({'op':'click','name':'File'}); tx2,_,_=await do({'op':'click','name':'File'},{'op':'click','name':'Page Setup'}); await do({'op':'click','name':'Cancel'})
            tx3,_,_=await call('read_screen'); raw=h.LEARNED.read_text(encoding='utf-8') if h.LEARNED.exists() else ''; print('  learned:',tx3[-700:]); ok('learning: next time it says what File opens, two steps ahead','Last time' not in tx and 'File: ' in tx3.split('Last time')[-1] and 'Page Setup' in tx3.split('Last time')[-1] and 'Portrait' in tx3.split('Last time')[-1],(one[0][:200],tx2[:300]))
            ok('learning: nothing you wrote is kept',raw and 'private' not in raw,raw[:600]); two=await do({'op':'click','name':'File'}); print(f'  opening a menu: {one[1]:.2f}s the first time, {two[1]:.2f}s once it knows')
            t=time.time(); tx,_,_=await do({'op':'click','name':'File'},{'op':'click','name':'Page Setup'},{'op':'click','name':'Landscape'},{'op':'click','name':'Cancel'}); ok('learning: the whole run in one go','clicked Cancel' in tx,(f'{time.time()-t:.2f}s',tx[:300]))
            await do({'op':'open','name':'calculator'}); tx,d,_=await do({'op':'open','name':'notepad'},{'op':'wait','seconds':10}); ok('waits: a pause ends when the window is ready',d<6 and 'notepad' in tx,(f'{d:.1f}s',tx[:120]))
            tx,d,_=await do({'op':'key','keys':'ctrl+p'},{'op':'wait','seconds':10}); ok('waits: and when a box has opened',d<5 and 'Print' in tx,(f'{d:.1f}s',tx[:200])); await do({'op':'click','name':'Cancel'})
            tx,d,_=await do({'op':'click','name':'File'},{'op':'key','keys':'escape'},{'op':'wait','seconds':3,'exact':True}); ok('waits: a delay you asked for is kept',d>=3,f'{d:.1f}s')
            h.save_settings(learn=False); tx,_,_=await call('read_screen'); ok('learning: off means off','Last time' not in tx,tx[-200:]); h.save_settings(learn=True)
            # ---- several jobs at once, sharing the mouse
            subprocess.run('taskkill /f /im notepad.exe & taskkill /f /im win32calc.exe',shell=True,capture_output=True); await asyncio.sleep(1)
            sums=lambda a,b: [{'op':'open','name':'calculator'},{'op':'click','name':a},{'op':'click','name':'Add'},{'op':'click','name':b},{'op':'click','name':'Equals'}]
            note=lambda t: [{'op':'open','name':'notepad'},{'op':'wait','name':'Text Editor','seconds':8},{'op':'type','text':t}]
            async def reads(*names):
                return {n:(await call('read_screen',{'job':n}))[0] for n in names}
            tx,d,_=await call('do_together',{'jobs':[{'job':'sums','actions':sums('9','8')},{'job':'one','actions':note('first note')},{'job':'two','actions':note('second note')}]}); print(tx[:1500]); shot('jobs.png')
            r_=await reads('sums','one','two'); ok('jobs: three at once, each in its own window',"'17'" in r_['sums'] and "'first note'" in r_['one'] and "'second note'" in r_['two'],(f'{d:.1f}s',{k:v[:260] for k,v in r_.items()}))
            tx,_,_=await call('do',{'job':'one','actions':[{'op':'type','text':' and more'}]}); r_=await reads('one','two'); ok('jobs: carry on with one later','and more' in r_['one'] and 'and more' not in r_['two'],{k:v[:200] for k,v in r_.items()})
            t=time.time(); both=await asyncio.gather(call('do',{'job':'one','actions':[{'op':'wait','seconds':3,'exact':True}]}),call('do',{'job':'two','actions':[{'op':'wait','seconds':3,'exact':True}]})); ok('jobs: separate agents overlap',time.time()-t<5.5 and all('waited' in x[0] for x in both),f'{time.time()-t:.1f}s')
            tx,_,im=await call('look',{'job':'sums'}); (R/'look_job.jpg').write_bytes(base64.b64decode(im[0].data)); ok('jobs: look brings its window forward','calc' in pc.info(u.GetForegroundWindow()).exe,pc.info(u.GetForegroundWindow()))
            tx,_,_=await call('do',{'job':'two','actions':[{'op':'key','keys':'alt+f4'},{'op':'wait','seconds':.5}]}); ok("jobs: follows its own window's pop-up box","Save" in tx,tx[:400])
            async def lose(yes):   # losing work is the user's choice, so answer the question like they would
                go=asyncio.create_task(call('do',{'job':'two','actions':[{'op':'click','name':"Don't Save"},{'op':'wait','seconds':.5}]})); end=time.time()+15
                while not pc.question() and not go.done() and time.time()<end: await asyncio.sleep(.05)
                box=pc.question(); u.PostMessageW(box or 0,0x111,6 if yes else 7,0); return bool(box),(await go)[0]
            up,tx=await lose(False); tx2,_,_=await call('read_screen',{'job':'two'}); ok("jobs: Don't Save asks first, and No keeps your work",up and "Don't Save" in tx2,(up,tx[:200],tx2[:300]))
            up,tx=await lose(True); tx2,_,_=await call('do',{'job':'two','actions':[{'op':'type','text':'WRONG'}]}); r_=await reads('one'); ok("jobs: a closed window never spills into another job's",'has closed' in tx2 and 'WRONG' not in r_['one'],(tx[:150],tx2[:200]))
            tx,_,_=await call('do_together',{'jobs':[{'job':'cmd','actions':[{'op':'open','name':'command prompt'},{'op':'type','text':'dir'}]},{'job':'one','actions':[{'op':'type','text':' still fine'}]}]}); r_=await reads('one'); ok('jobs: terminal still blocked, the other job carries on','is blocked' in tx and 'still fine' in r_['one'],tx[:300])
            [u.PostMessageW(x,0x10,0,0) for x in pc.all() if 'command prompt' in pc.info(x).title.lower()]; await asyncio.sleep(1); tx,_,_=await call('do',{'job':'two','actions':note('again')})
            job=asyncio.gather(call('do',{'job':'one','actions':[{'op':'wait','seconds':5,'exact':True},{'op':'type','text':'NO'}]}),call('do',{'job':'two','actions':[{'op':'wait','seconds':5,'exact':True},{'op':'type','text':'NO'}]})); await asyncio.sleep(.6); h.post(h.CONTROL,'stop'); t=time.time(); both=await job
            ok('jobs: stop stops them all',time.time()-t<2 and all('Stopped' in x[0] for x in both),[x[0][:80] for x in both]); tx,_,_=await call('do',{'job':'sums','actions':[{'op':'click','name':'7'}]}); ok('jobs: an idle job hears about the stop','stopped this job' in tx,tx[:100]); h.post(h.CONTROL,'go'); await asyncio.sleep(.5)
            # ---- a launcher that's slow, hides itself and starts its game as another program, while other jobs carry on
            fm=Path('tests/fake_minecraft').resolve(); st=fm/'state.txt'; st.write_text(''); bp=Path(sys.base_prefix); cp=__import__('shutil').copy; cp(bp/'python.exe',bp/'MinecraftLauncher.exe'); cp(bp/'pythonw.exe',bp/'javaw.exe')
            lnk=("$l=(New-Object -ComObject WScript.Shell).CreateShortcut(\"$env:ProgramData\\Microsoft\\Windows\\Start Menu\\Programs\\Minecraft Launcher.lnk\");$l.TargetPath='"+str(bp/'MinecraftLauncher.exe')+"';$l.Arguments='\"'+'"+str(fm/'minecraft.py')+"'+'\"';$l.WindowStyle=7;$l.Save()")
            Path('lnk.ps1').write_text(lnk); print(subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','lnk.ps1'],capture_output=True,text=True)); await asyncio.sleep(8)
            tx,d,_=await call('do_together',{'jobs':[{'job':'sums','actions':sums('9','8')},{'job':'game','actions':[{'op':'open','name':'minecraft'}]}]}); ok("launcher: a slow app doesn't hold up the others",d<9 and 'still going' in tx and 'clicked Equals' in tx,f'{d:.1f}s {tx[:300]} {tx[-250:]}'); print('  the machine stood still at:',[x for x in STILL if x[0]>time.time()-d-2],'of',len(STILL))
            def drawn(im): i=__import__('PIL.Image').Image.open(__import__('io').BytesIO(base64.b64decode(im[0].data))).convert('RGB'); return abs(i.getpixel((60,i.height-60))[0]-58)<12
            await call('look',{'job':'sums'}); tx,d,im=await call('look',{'job':'game'}); ok('launcher: opened in the end, and the picture is of it','opened Minecraft Launcher' in tx and im and drawn(im),f'{d:.1f}s {tx[:200]}')
            tx,d,_=await call('do_together',{'jobs':[{'job':'game','actions':[{'op':'click','x':428,'y':180,'label':'PLAY'},{'op':'wait','name':'Minecraft 1.21.4','seconds':40},{'op':'wait','name':'Singleplayer','seconds':20}]},{'job':'sums','actions':[{'op':'click','names':['6','Add','7','Equals']}]}]}); tx,d,im=await call('read_screen',{'job':'game'}); ok('launcher: the job moves to the game','javaw.exe' in tx and 'picture' in tx and 'found Minecraft 1.21.4' in tx,tx[:400])
            ok('launcher: reads the words in the game','found Singleplayer' in tx and all('Words '+n in tx for n in ('Singleplayer','Multiplayer','Quit Game')) and 'Button' not in tx,f'{d:.1f}s {tx[:700]}'); ok('launcher: a picture comes back with it',im and drawn(im) and 'no need for look' in tx,tx[-150:])
            await call('look',{'job':'sums'}); tx,_,im=await call('look',{'job':'game'}); im and (R/'look_game.jpg').write_bytes(base64.b64decode(im[0].data)); ok('launcher: the picture is of the game',im and drawn(im),tx[:200])
            # by name, with the other job's window in front to begin with. The last one is under a heading that says the same
            tx,d,_=await call('do',{'job':'game','actions':[{'op':'click','name':'Nope'}]}); ok('launcher: a name that is not there','Nothing called' in tx and st.read_text().count('clicked')==1,f'{d:.1f}s {tx[:200]}')
            tx,d,im=await call('do',{'job':'game','actions':[{'op':'click','name':'Singleplayer'},{'op':'click','name':'Create New World'},{'op':'wait','name':'Cancel'}]}); ok('launcher: clicks in the game by name','clicked Singleplayer; clicked Create New World; found Cancel' in tx and 'clicked Create New World' in st.read_text() and im and drawn(im),f'{d:.1f}s {tx[:500]}')
            tx,d,_=await call('do',{'job':'game','actions':[{'op':'click','name':'Create New World'},{'op':'wait','name':'playing in the new world','seconds':20}]}); ok('launcher: waits for words in the game','found playing' in tx,f'{d:.1f}s {tx[:400]}')
            lg=h.LOG.read_text(encoding='utf-8',errors='replace'); ok('log: says when there were agents','do_together, 2 agents: game, sums' in lg and 'game: clicked Singleplayer' in lg and "can't read words" not in lg,[x for x in lg.splitlines() if 'picture' in x or 'scan' in x][-5:])
            await asyncio.sleep(1); r_=await reads('sums'); ok('launcher: a new world, all the way','in a new world' in st.read_text() and 'WRONG' not in st.read_text() and st.read_text().count('launcher window')==1 and "'13'" in r_['sums'],st.read_text())
            subprocess.run('taskkill /f /im javaw.exe & taskkill /f /im MinecraftLauncher.exe',shell=True,capture_output=True)
            # ---- each on our own monitor: left half is yours, right half is Claude's
            subprocess.run('taskkill /f /im notepad.exe & taskkill /f /im msedge.exe & taskkill /f /im win32calc.exe',shell=True,capture_output=True); await asyncio.sleep(1)
            h.save_settings(screens=[[0,0,512,768],[512,0,1024,768]],screen=2); await asyncio.sleep(2.5)
            h.post(h.OPEN,True); await asyncio.sleep(.6); l,_,rr,_=pc.rect(bar()); ok('bar sits on your screen', (l+rr)/2<300, pc.rect(bar())); pc.key([],'escape'); await asyncio.sleep(.4); ok('Esc hides it', not u.IsWindowVisible(bar()))
            u.ShowWindow(h.claude_window(pc),6)
            mine=Path('mine.txt').resolve(); mine.write_text(''); subprocess.Popen(['notepad.exe',str(mine)]); await asyncio.sleep(2)
            me=u.GetForegroundWindow(); u.SetWindowPos(me,None,0,0,500,400,0x14); pc.mouse(200,200,'left',False,False,None); await asyncio.sleep(.5)
            import threading, collections
            seen=collections.Counter(); moved=[0]; run=[True]
            def watch():
                P=pc.w.POINT(); 
                while run[0]:
                    f=u.GetForegroundWindow(); seen['mine' if f==me else pc.info(f).exe if f else 'none']+=1; u.GetCursorPos(ctypes.byref(P)); moved[0]+=abs(P.x-200)+abs(P.y-200)>3; time.sleep(.01)
            def report(n):
                tot=sum(seen.values()); x=f"focus {dict(seen)}, mouse moved in {moved[0]} of {tot}"; seen.clear(); moved[0]=0; return x
            threading.Thread(target=watch,daemon=True).start()
            tx,d,_=await do({'op':'open','name':'calculator'}); print('  open:',report(0)); ok('apart: app opens on Claude screen', pc.rect(next((x for x in pc.all() if 'calc' in pc.info(x).exe),me))[0]>=500,(f'{d:.1f}s',tx[:80]))
            ok('apart: you keep the focus',u.GetForegroundWindow()==me,pc.info(u.GetForegroundWindow()).title); report(0)
            tx,d,_=await do({'op':'click','name':'7'},{'op':'click','name':'Add'},{'op':'click','name':'8'},{'op':'click','name':'Equals'}); tx2,_,_=await call('read_screen'); st=(sum(v for k,v in seen.items() if k!='mine'),moved[0]); ok('apart: calculator without touching your mouse','15' in tx2 and st==(0,0),(f'{d:.1f}s',report(0),tx2[:300]))
            other=Path('other.txt').resolve(); other.write_text(''); subprocess.Popen(['notepad.exe',str(other)]); await asyncio.sleep(1.5); o=u.GetForegroundWindow(); u.SetWindowPos(o,None,530,20,470,400,0x14); pc.focus(me); await asyncio.sleep(.5); report(0)
            # you keep typing while Claude types too
            def me_typing():
                for i in range(40):
                    pc2.type(str(i%10)); time.sleep(.05)
            pc2=pc; th=threading.Thread(target=me_typing); th.start()
            tx,d,_=await do({'op':'type','text':'written by Claude'}); th.join(); st=(sum(v for k,v in seen.items() if k!='mine'),moved[0]); print('  type:',report(0),tx[:300])
            pc.key(['ctrl'],'s'); await asyncio.sleep(1); ok('apart: both type at once', mine.read_text()=='0123456789'*4 and 'written by Claude' in tx and st==(0,0),(mine.read_text(),))
            tx,d,_=await do({'op':'key','keys':'ctrl+s'}); await asyncio.sleep(.7); ok('apart: borrows, then gives back',other.read_text()=='written by Claude' and u.GetForegroundWindow()==me,(repr(other.read_text()),report(0),tx[:100]))
            tx,d,_=await do({'op':'click','name':'File'},{'op':'click','name':'Exit'}); await asyncio.sleep(.5); ok('apart: menus',not u.IsWindow(o) and u.GetForegroundWindow()==me,(report(0),tx[:200]))
            page=Path('p.html').resolve(); page_form=('<title>Form</title><h1>Form page</h1><input aria-label="Your name" id=a onkeydown="if(event.key==&quot;Enter&quot;)r.textContent=&quot;entered &quot;+a.value"><button onclick="r.textContent=&quot;hi &quot;+a.value">Greet</button><p id=r>none</p><div style="height:3000px">tall</div><button>Bottom button</button>'); page.write_text(page_form)
            import http.server,functools; web=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(page.parent))); threading.Thread(target=web.serve_forever,daemon=True).start()
            tx,d,_=await do({'op':'url','url':f'http://127.0.0.1:{web.server_port}/p.html'},{'op':'wait','name':'Form page','seconds':15}); ok('apart: browser opens',"found Form page" in tx and u.GetForegroundWindow()==me,(f'{d:.1f}s',report(0),tx[:200])); shot('apart.png'); print('  look:',[ (pc.info(x).title,pc.rect(x)) for x in pc.all()][:5])
            tx,d,_=await do({'op':'click','name':'Your name'},{'op':'type','text':'Sam'},{'op':'click','name':'Greet'}); await asyncio.sleep(.4); tx2,_,_=await call('read_screen'); ok('apart: web form','hi Sam' in tx2 and u.GetForegroundWindow()==me,(report(0),tx[:200]))
            tx,d,_=await do({'op':'click','name':'Your name'},{'op':'key','keys':'enter'}); await asyncio.sleep(.4); tx2,_,_=await call('read_screen'); ok('apart: Enter on a web page','entered Sam' in tx2,(report(0),))
            page.write_text('<title>Pay</title><h1>Pay page</h1><input aria-label="Email"><button onclick="document.title=1">Buy now</button><input type=password aria-label="Secret" id=s>')
            tx,d,_=await do({'op':'url','url':f'http://127.0.0.1:{web.server_port}/p.html'},{'op':'wait','name':'Pay page','seconds':15},{'op':'click','name':'Email'},{'op':'key','keys':'tab'})
            async def no():
                await asyncio.sleep(1.2); d_=u.FindWindowW('#32770','Hands'); print('  asked:',bool(d_)); u.PostMessageW(d_,0x111,7,0)
            job=asyncio.create_task(no()); tx,d,_=await do({'op':'key','keys':'enter'}); await job; ok('apart: Tab to Buy now still asks','declined' in tx,tx[:200])
            tx,d,_=await do({'op':'click','name':'Secret'},{'op':'type','text':'x'}); ok('apart: password refused','password field' in tx,tx[:200])
            fold=Path('del_test').resolve(); fold.mkdir(exist_ok=True); (fold/'essay.docx').write_text('x'); h.save_settings(screens=None,screen=0); subprocess.Popen(['explorer.exe',str(fold)]); await asyncio.sleep(4)
            async def no3():
                e=time.time()+12
                while not u.FindWindowW('#32770','Hands') and time.time()<e: await asyncio.sleep(.2)
                x=u.FindWindowW('#32770','Hands'); await asyncio.sleep(.3); u.PostMessageW(x,0x111,7,0); return bool(x)
            outs=[]
            for a_ in ([{'op':'click','name':'essay.docx'},{'op':'key','keys':'delete'}],[{'op':'click','name':'essay.docx'},{'op':'type','text':'','clear':True}]):
                job=asyncio.create_task(no3()); tx,_,_=await do(*a_); outs.append((await job,tx[:220]))
            ok('deleting files always asks',all(o[0] and 'declined' in o[1] for o in outs) and (fold/'essay.docx').exists(),outs)
            [u.PostMessageW(x,0x10,0,0) for x in pc.all() if pc.info(x).title.startswith('del_test')]; h.save_settings(screens=[[0,0,512,768],[512,0,1024,768]],screen=2); await asyncio.sleep(1.5); pc.focus(me); pc.mouse(200,200,'none',False,False,None); await asyncio.sleep(.5); report(0)
            tx,d,_=await do({'op':'scroll','direction':'down','amount':30}); print('  scroll:',report(0),tx[:300]); shot('scrolled.png')
            async def no2():
                e=time.time()+20
                while not u.FindWindowW('#32770','Hands') and time.time()<e: await asyncio.sleep(.2)
                await asyncio.sleep(.3); u.PostMessageW(u.FindWindowW('#32770','Hands'),0x111,7,0)
            page2=Path('q.html').resolve(); page2.write_text(page_form); u.SetForegroundWindow(me); pc.focus(me); await asyncio.sleep(.5); report(0)
            tx,d,_=await call('do_together',{'jobs':[{'job':'sums','actions':sums('6','8')},{'job':'note','actions':note('jobs note')},{'job':'web','actions':[{'op':'url','url':f'http://127.0.0.1:{web.server_port}/q.html'},{'op':'wait','name':'Form page','seconds':15},{'op':'click','name':'Your name'},{'op':'type','text':'Ann'},{'op':'click','name':'Greet'}]}]}); print('  jobs:',f'{d:.1f}s',report(0),tx[:1500]); shot('jobs_apart.png')
            await asyncio.sleep(.4); r_=await reads('sums','note','web'); ok('apart: three jobs at once',"'14'" in r_['sums'] and "'jobs note'" in r_['note'] and 'hi Ann' in r_['web'],{k:v[:260] for k,v in r_.items()}); ok('apart: jobs leave your window alone',mine.read_text()=='0123456789'*4 and u.GetForegroundWindow()==me,pc.info(u.GetForegroundWindow()))
            cur=lambda n: u.FindWindowW(None,f'Hands cursor: {n}'); report(0)  # each job's own cursor
            job=asyncio.create_task(call('do_together',{'jobs':[{'job':'sums','actions':[{'op':'click','name':'7'},{'op':'wait','seconds':3,'exact':True}]},{'job':'note','actions':[{'op':'type','text':'!'},{'op':'wait','seconds':3,'exact':True}]}]})); await asyncio.sleep(2)
            cs=[cur('sums'),cur('note')]; tips=[(pc.rect(x)[0]+3,pc.rect(x)[1]+3) for x in cs if x]; seven=next((i for i in pc.scan(next(x for x in pc.all() if 'calc' in pc.info(x).exe)) if i.name=='7' and i.kind=='Button'),None)
            aff=[]
            for x in cs: v=ctypes.c_uint(); u.GetWindowDisplayAffinity(ctypes.c_void_p(x),ctypes.byref(v)); aff.append(v.value)
            ok('cursors: one for each job, on the thing it clicked',all(cs) and all(u.IsWindowVisible(x) for x in cs) and seven and abs(tips[0][0]-seven.centre[0])<12 and abs(tips[0][1]-seven.centre[1])<12 and tips[0]!=tips[1],(tips,seven and seven.centre))
            under=[pc.at(*t) for t in tips]; ok('cursors: click straight through, and hidden from Claude',all(i and i.exe!='self' for i in under) and aff==[0x11,0x11],([i and (i.exe,i.name) for i in under],aff))
            await job; st=sum(v for k,v in seen.items() if k!='mine'); ok('cursors: never take your focus or mouse',st==0 and moved[0]==0 and u.GetForegroundWindow()==me,report(0))
            await asyncio.sleep(2); ok('cursors: gone once each job has finished',not cur('sums') and not cur('note'))
            waits=lambda n: call('do_together',{'jobs':[{'job':j,'actions':[{'op':'wait','seconds':n,'exact':True},{'op':'scroll','direction':'up','amount':1}]} for j in ('sums','note')]})
            job=asyncio.create_task(waits(4)); await asyncio.sleep(1.5); both=bool(cur('sums') and cur('note')); h.post(h.CONTROL,{'stop':'sums'}); await asyncio.sleep(.6); one=(bool(cur('sums')),bool(cur('note'))); tx,d,_=await job
            ok('activity: stop one job and the other carries on',both and one==(False,True) and 'Job sums: Stopped' in tx and 'scrolled up' in tx.split('Job note:')[1],(both,one,tx[:400]))
            await do({'op':'wait','seconds':.1,'exact':True}); await asyncio.sleep(.4); seen_=json.loads(h.CURSORS.read_text())['data']; ok('activity: lists what Claude is doing',seen_.get('Claude',{}).get('text')=='Done: waited',seen_)
            tx,_,_=await call('do',{'job':'sums','actions':[{'op':'open','name':'calculator'}]}); job=asyncio.create_task(waits(5)); await asyncio.sleep(1.5); ok('cursors: back while they work',cur('sums') and cur('note'),tx[:200])
            h.post(h.CONTROL,'stop'); await asyncio.sleep(.6); await job; ok('cursors: gone when you press Stop',not cur('sums') and not cur('note')); told=[(await call('do',{'job':j,'actions':[{'op':'wait','seconds':0}]}))[0] for j in ('sums','note','web')]; ok('cursors: every job was told about the stop',all('topped' in x for x in told),told); h.post(h.CONTROL,'go'); await asyncio.sleep(.3)
            for n in range(3):  # five at once, over and over
                kill=[x for x in pc.all() if pc.rect(x)[0]>=500 and pc.info(x).exe in ('notepad.exe','win32calc.exe')]; [subprocess.run(['taskkill','/f','/pid',str(pc.pid(x))],capture_output=True) for x in kill]; await asyncio.sleep(1)
                tx,d,_=await call('do_together',{'jobs':[{'job':f'n{i}','actions':note(f'round {n} note {i}')+[{'op':'type','text':f' end {i}'}]} for i in range(4)]+[{'job':'sums','actions':sums(str(n+5),'8')}]}); r_=await reads('n0','n1','n2','n3','sums')
                ok(f'apart: five jobs, round {n+1}',all(f"'round {n} note {i} end {i}'" in r_[f'n{i}'] for i in range(4)) and f"'{n+13}'" in r_['sums'] and u.GetForegroundWindow()==me and mine.read_text()=='0123456789'*4,(f'{d:.1f}s',pc.info(u.GetForegroundWindow()),mine.read_text(),{k:v[60:150] for k,v in r_.items()}))
            await call('do',{'job':'web','actions':[{'op':'url','url':f'http://127.0.0.1:{web.server_port}/q.html'},{'op':'wait','name':'Form page','seconds':15}]}); await call('do',{'job':'web','actions':[{'op':'key','keys':'ctrl+w'},{'op':'wait','seconds':1}]}); tx,_,_=await call('do',{'job':'web','actions':[{'op':'scroll','direction':'down'}]}); ok('apart: closing its browser window never moves it to another','has closed' in tx and any('msedge' in pc.info(x).exe and pc.info(x).title for x in pc.all()),(tx[:200],[pc.info(x).title for x in pc.all()][:8]))
            page2.write_text('<title>Pay</title><h1>Pay page</h1><button onclick="document.title=1">Buy now</button>'); job=asyncio.create_task(no2())
            tx,_,_=await call('do_together',{'jobs':[{'job':'web','actions':[{'op':'url','url':f'http://127.0.0.1:{web.server_port}/q.html?pay'},{'op':'wait','name':'Pay page','seconds':15},{'op':'click','name':'Buy now'}]},{'job':'sums','actions':[{'op':'click','name':'7'}]}]}); await job; ok('apart: a job still asks before Buy now','declined' in tx and 'clicked 7' in tx,tx[:500])
            run[0]=False; h.save_settings(screens=None,screen=0)
    t=time.time(); ok('bar closes after Claude',await wait(lambda: not bar(),70),f'{time.time()-t:.0f}s')
async def guard(): await asyncio.wait_for(main(),600)
try: asyncio.run(guard())
except BaseException as e:
    bad+=1; x=e
    while getattr(x,'exceptions',None): x=x.exceptions[0]
    print('CRASH',''.join(traceback.format_exception(x))[-1500:])
h.Ears.start=lambda s:None
try:  # "While I talk": the real pop-up sends to the stand-in app without waiting for you to finish
    cu=ctypes.windll.user32; cu.ShowWindow(cu.FindWindowW(None,'Claude'),9); time.sleep(5); SENT.write_text(''); NOTES.write_text('')
    h.save_settings(live=False,instant=False); b=h.Bar(); b.alone=-999; b.switch_live(); b.s.speaking.set(); at={}; t0=time.time()
    def flip(): b.ears.on=not b.ears.on; return b.ears.on
    b.ears.toggle=flip; b.ears.lost=lambda: False; b.summon(talk=False); b.toggle_mic()
    say=lambda t: b.s.ui.put(('heard',t))
    def watch2():
        now=time.time()-t0
        for line in SENT.read_text().splitlines(): at.setdefault(line.removeprefix(h.ASK),(round(now,1),b.ears.on,b.mode))
        if len(at)<3 and now<25: b.root.after(50,watch2)
        else: b.root.after(1500,b.root.destroy)
    b.root.after(1500,lambda: say('Open Notepad.')); b.root.after(1900,lambda: say('Type hello.')); b.root.after(2400,lambda: say('And save it.')); b.root.after(5000,lambda: say('Then close it.')); b.root.after(50,watch2); b.root.mainloop()
    one_,two_=at.get('Open Notepad.'),at.get('Type hello. And save it.')
    ok('while I talk: starts before you finish',one_ and one_[1] and b.s.speaking.is_set(),at)
    ok("while I talk: the rest goes too, though Claude is still busy",one_ and two_ and two_[1] and two_[0]-one_[0]<3.5 and list(at)==['Open Notepad.','Type hello. And save it.','Then close it.'] and NOTES.read_text().count('now ')>=2,(at,NOTES.read_text()))
except Exception: bad+=1; traceback.print_exc(file=sys.stdout)
try:  # what the bar and drawings look like
    b=h.Bar(); b.alone=-999; import mss,mss.tools
    au=ctypes.windll.user32; au.SetWindowDisplayAffinity.argtypes=[ctypes.c_void_p,ctypes.c_uint]
    def snap(n):
        _,hw=b.handle(); au.SetWindowDisplayAffinity(hw,0); b.root.update(); time.sleep(.5)
        with mss.MSS() as m: g=m.grab(m.monitors[1]); mss.tools.to_png(g.rgb,g.size,output=str(R/n))
    def one(): b.s.ui.put(('voice','graphics card')); b.root.after(400,two)
    def two():
        snap('panel.png'); b.listening('Open Spotify and play some jazz'); b.mic.config(text='Listening',bg='#b8553a'); b.say('Listening. Stop talking and it sends itself.'); snap('listening.png'); b.show('strip'); b.say('Claude clicked Play'); snap('strip.png')
        E=lambda x,y,t,s: dict(x=x,y=y,text=t,slot=s,busy=True,n=1); b.herd({'music':E(560,110,'Clicking Play',1),'shopping':E(700,250,'Typing',2),'weather':E(1000,330,'Waiting for Today',3),'Claude':E(300,300,'Clicking Equals',0)})
        for _ in range(60): b.root.update(); time.sleep(.02)
        au.GetAncestor.restype=ctypes.c_void_p; [au.SetWindowDisplayAffinity(ctypes.c_void_p(au.GetAncestor(c['win'].winfo_id(),2)),0) for c in b.crowd.values()]; snap('cursors.png'); b.root.destroy()
    b.root.after(800,one); b.root.mainloop()
except Exception: bad+=1; traceback.print_exc(file=sys.stdout)
try:  # speech
    ps="Add-Type -AssemblyName System.Speech;$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;$f=New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono);$s.SetOutputToWaveFile((Join-Path (Get-Location) 's.wav'),$f);$s.Speak('Open Spotify, and play some jazz. Then turn the volume down a little bit.');$s.Dispose()"
    subprocess.run(['powershell','-NoProfile','-Command',ps],check=True); import numpy as np, wave
    w=wave.open('s.wav'); a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype('float32')/32768; e=h.Ears(h.Shared()); t=time.time(); e.load(); print(f'speech model load {time.time()-t:.1f}s')
    out=[]; c=h.Chopper(lambda x: out.append(e.transcribe(x)),lambda o:0); a=np.concatenate([np.zeros(16000,'float32'),a,np.zeros(16000,'float32')])
    for i in range(0,len(a)-480,480): c.feed(a[i:i+480])
    ok('speech','jazz' in ' '.join(out).lower(),out)
except Exception: bad+=1; traceback.print_exc(file=sys.stdout)
try:  # out loud: recorded speech, at talking speed, through the real pop-up with "While I talk" on
    ps2=ps.replace('s.wav','s2.wav').replace('Open Spotify, and play some jazz. Then turn the volume down a little bit.','Open Notepad. Type a shopping list with milk and eggs. Then add bread to the list. After that, open the calculator. And work out twelve times nine.'); assert ps2!=ps
    subprocess.run(['powershell','-NoProfile','-Command',ps2],check=True); w=wave.open('s2.wav'); a2=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype('float32')/32768
    import threading; SENT.write_text(''); h.save_settings(live=True); b=h.Bar(); b.alone=-999; E=b.ears; E.model=e.model; E.load=lambda: None; threading.Thread(target=E.work,daemon=True).start(); T={}; got=[]
    def feed():
        t=time.time(); T['start']=t
        for i in range(10**6):
            if not E.on: T['mic off']=round(time.time()-t,1); return
            x=a2[i*480:i*480+480]
            if len(x)<480: T.setdefault('talking ends',round(time.time()-t,1)); x=np.random.normal(0,.0005,480).astype('float32')
            E.chop.feed(x); time.sleep(max(0,t+(i+1)*.03-time.time()))
    def mic():
        E.on=not E.on
        if E.on: E.chop=h.Chopper(E.phrase,E.speaking); threading.Thread(target=feed,daemon=True).start()
        else: E.chop.flush()
        return E.on
    def watch3():
        L=SENT.read_text().splitlines()
        while len(got)<len(L): got.append((round(time.time()-T['start'],1),L[len(got)]))
        if time.time()-T['start']<45 and not ('mic off' in T and not b.pending and time.time()-T['start']>T['mic off']+6): b.root.after(50,watch3)
        else: b.root.destroy()
    E.toggle=mic; E.lost=lambda: False; b.summon(talk=False); b.root.after(800,lambda:(b.toggle_mic(),b.root.after(100,watch3))); b.root.mainloop(); words=' '.join(x[1] for x in got).lower(); T.pop('start'); print('  heard:',got,T)
    ok('out loud: starts while you are still talking',got and got[0][0]<T['talking ends'] and 'notepad' in got[0][1].lower(),got[:1])
    ok('out loud: nothing lost',all(x in words for x in ('notepad','milk','eggs','bread','calculator')) and ('nine' in words or '9' in words),words)
    ok('out loud: the mic turns itself off',4<T.get('mic off',0)-T['talking ends']<12,T)
except Exception: bad+=1; traceback.print_exc(file=sys.stdout)
try:  # instant commands, out loud: one breath, no pauses
    for n_ in ('notepad.exe','win32calc.exe','CalculatorApp.exe'): subprocess.run(['taskkill','/f','/im',n_],capture_output=True)
    ps3=ps.replace('s.wav','s3.wav').replace('Open Spotify, and play some jazz. Then turn the volume down a little bit.','Open Notepad and then find a recipe for pancakes with blueberries and maple syrup for six people'); assert ps3!=ps
    subprocess.run(['powershell','-NoProfile','-Command',ps3],check=True); w=wave.open('s3.wav'); a2=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype('float32')/32768
    a2=a2[:np.nonzero(np.abs(a2)>.01)[0][-1]+1]; SENT.write_text(''); h.save_settings(live=False,instant=True); b=h.Bar(); b.alone=-999; E=b.ears; E.model=e.model; E.load=lambda: None; threading.Thread(target=E.work,daemon=True).start(); T={}; got=[]; fw=ctypes.windll.user32.FindWindowW
    def watch4():
        now=round(time.time()-T['start'],1); fw('Notepad',None) and T.setdefault('notepad opens',now); L=SENT.read_text().splitlines()
        while len(got)<len(L): got.append((now,L[len(got)]))
        if now<30 and not got: b.root.after(50,watch4)
        else: b.root.after(500,b.root.destroy)
    E.toggle=mic; E.lost=lambda: False; b.summon(talk=False); b.root.after(4000,lambda:(b.toggle_mic(),b.root.after(100,watch4))); b.root.mainloop(); print('  one breath:',got,T,'listening ahead takes',round(E.took,2),'s')
    ok('instant: opens Notepad itself','notepad opens' in T,T); ok('instant: Claude gets the rest, and knows',got and 'already done: open notepad' in got[0][1].lower() and 'pancakes' in got[0][1],got)
    b=h.Bar(); b.root.update(); [time.sleep(.1) for _ in range(50) if not (b.pc and b.pc.apps)]; b.claude_at=0; go_=lambda t: b.pool.submit(b._instant,h.instant(t,b.pc.apps)[0],b.send_no).result(30); t=time.time(); r1=go_('open calculator'); t1=time.time()-t
    t=time.time(); r2=[go_('click 7'),go_('click add'),go_('click 8'),go_('click equals')]; t2=time.time()-t; seen_=[i.name+i.value for i in b.pc.scan(b.pc.target().hwnd)]; ok('instant: opens and clicks',r1 and all(r2) and any('15' in x for x in seen_),f'open {t1:.2f}s, 4 clicks {t2:.2f}s {r1} {r2}')
    t=time.time(); r3=go_('turn it down a bit'); ok('instant: volume key',r3,f'{time.time()-t:.2f}s'); ok("instant: won't guess",not go_('click nothing like it') and h.instant('click delete',b.pc.apps) is None); b.root.destroy()
except Exception: bad+=1; traceback.print_exc(file=sys.stdout)
h.save_settings(live=False); print('ALL PASSED' if not bad else f'FAILED {bad}'); sys.stdout.flush(); os._exit(0)

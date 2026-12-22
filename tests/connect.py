import json,sys,time,zipfile,subprocess; sys.path.insert(0,'src'); import hands as h
srv=json.loads(zipfile.ZipFile(h.EXTENSION).read('manifest.json'))['server']['mcp_config']
p=subprocess.Popen([srv['command'],*srv['args']],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
e=time.time()+40
while not h.READY.exists() and time.time()<e: time.sleep(.5)
print('setup noticed the connection:',h.READY.exists()); time.sleep(1)
subprocess.run([sys.executable,'snap.py','results/setup_end.png']); p.stdin.close(); time.sleep(1)

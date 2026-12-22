import asyncio,sys,os,time
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
sys.stdout.reconfigure(encoding='utf-8')
async def main():
    async with stdio_client(StdioServerParameters(command=sys.executable,args=['src/hands.py','--mcp'],env=dict(os.environ))) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize(); print('second chat ready',time.strftime('%X'),flush=True)
            async def go(name,a):
                t=time.time(); res=await s.call_tool('do',a); print(name,f'{time.time()-t:.1f}s',time.strftime('%X'),' '.join(c.text for c in res.content if c.type=='text')[:170].replace('\n',' '),flush=True)
            await asyncio.sleep(max(0,float(sys.argv[1])-time.time()%100000)) if len(sys.argv)>1 else None
            await go('plain',{'actions':[{'op':'open','name':'notepad'},{'op':'type','text':'yyy'}]})
            await go('job',{'job':'other','actions':[{'op':'open','name':'calculator'},{'op':'click','names':['Clear','8','Add','8','Equals']}]})
asyncio.run(main()); os._exit(0)

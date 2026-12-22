const {app,BrowserWindow,ipcMain}=require('electron'),fs=require('fs');
app.whenReady().then(()=>{const w=new BrowserWindow({width:900,height:620,x:40,y:20,title:'Claude',webPreferences:{nodeIntegration:true,contextIsolation:false}});w.loadFile('index.html');});
ipcMain.on('sent',(e,t)=>fs.appendFileSync(process.env.SENT,t+'\n'));
ipcMain.on('note',(e,t)=>fs.appendFileSync(process.env.SENT+'.notes',t+'\n'));

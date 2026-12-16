"""Bounded actual desktop trials; owns host directory lock and restores settings."""
import pathlib,os,sys,json,subprocess,time,urllib.parse
root=pathlib.Path(__file__).resolve().parents[1];out=root/'artifacts/live-round2/stremio-sol'
sys.path.insert(0,str(root/'artifacts/live-round2/python-deps'))
from pycaw.pycaw import AudioUtilities
from PIL import ImageGrab
from pywinauto import Application,mouse
lock=root/'artifacts/live-round2/host.lock';lock.mkdir();(lock/'owner').write_text('stremio-sol')
settings=pathlib.Path(os.environ['LOCALAPPDATA'])/'WGTun/settings.json';original=settings.read_bytes() if settings.exists() else None
exe=root/'artifacts/live-round2/fresh/backend/WGTun.Service.exe'
app=pathlib.Path(os.environ['LOCALAPPDATA'])/'Programs/Stremio/stremio-shell-ng.exe'
url='https://download.blender.org/durian/trailer/sintel_trailer-480p.mp4'
report={'url':url,'trials':{}};owned=False
def run(args,data=None):
 p=subprocess.run(list(map(str,args)),input=json.dumps(data) if data is not None else None,capture_output=True,text=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW)
 try:return json.loads(p.stdout)
 except:return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
def backend(action,data=None):return run([exe,action],data)
def snap(name):
 ImageGrab.grab().save(str(out/(name+'.png')))
 return run(['powershell','-NoProfile','-Command',"Get-NetTCPConnection | Where-Object {$_.OwningProcess -in @(217820,209284)} | Select-Object OwningProcess,LocalAddress,LocalPort,RemoteAddress,RemotePort,State | ConvertTo-Json -Compress"])
volume=AudioUtilities.GetSpeakers().EndpointVolume
try:
 assert volume.GetMute()==1,'Endpoint must already be muted'
 report['statusBefore']=backend('status');assert not report['statusBefore'].get('connected'),'Existing connection active'
 report['originHead']=run(['curl.exe','--noproxy','*','--max-time','15','-I',url])
 for profile,name in [(2,'byedpi'),(3,'zapret'),(0,'warp')]:
  r=report['trials'][name]={}
  config={'profile':profile,'scope':1,'ruleSchemaVersion':2,'autoConnect':False,'detailedLogs':True,'dpi':{'engine':'byedpi','presetId':'byedpi-standard'},'zapretDpi':{'engine':'zapret','presetId':'zapret-standard'},'rules':[{'type':5,'value':n,'enabled':True,'action':0,'protocol':'TCP + UDP'} for n in ['stremio-shell-ng.exe','stremio-runtime.exe']]}
  owned=True;r['connect']=backend('connect',config)
  try:
   if r['connect'].get('success'):
    assert volume.GetMute()==1
    subprocess.Popen([str(app),'stremio:///player/'+urllib.parse.quote(json.dumps({'url':url}),safe='')],creationflags=subprocess.CREATE_NO_WINDOW)
    time.sleep(5)
    try:Application(backend='win32').connect(process=217820).top_window().set_focus()
    except Exception as e:r['focusError']=str(e)
    mouse.move(coords=(1760,900));r['at5s']=snap(name+'-5s')
    time.sleep(10);mouse.move(coords=(1760,900));r['at15s']=snap(name+'-15s');r['muteVerified']=volume.GetMute()==1
    r['logs']=backend('logs');r['status']=backend('status')
   else:r['playback']='Not attempted: engine connection failed'
  finally:
   r['disconnect']=backend('disconnect');owned=False
  (out/'engines.json').write_text(json.dumps(report,indent=2))
finally:
 if owned:report['finalDisconnect']=backend('disconnect')
 if original is not None:settings.write_bytes(original)
 elif settings.exists():settings.unlink()
 report['settingsRestored']=(settings.read_bytes() if settings.exists() else None)==original
 report['statusAfter']=backend('status')
 (out/'engines.json').write_text(json.dumps(report,indent=2))
 if (lock/'owner').read_text()=='stremio-sol':(lock/'owner').unlink();lock.rmdir()
 with (root/'artifacts/live-round2/coordination.md').open('a') as f:f.write('\nstremio-sol engine trials finished; host released; settings restored. See stremio-sol/engines.json.\n')
print(json.dumps(report))

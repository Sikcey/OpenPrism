"""Decode a generated legal silent clip through the actual Stremio server, no UI/audio device."""
import functools, http.server, json, os, pathlib, socket, subprocess, threading, time, urllib.parse, urllib.request
root = pathlib.Path(__file__).resolve().parents[1]
out = root/'artifacts/admin-runner/continuation-low/stremio'
out.mkdir(parents=True,exist_ok=True)
app = pathlib.Path(os.environ['LOCALAPPDATA'])/'Programs/Stremio'
flags = subprocess.CREATE_NO_WINDOW
report = {'limits':'Actual installed Stremio HTTP proxy server and silent video decoding; local generated clip, no GUI/player, external/provider stream or capture-routing proof.'}
def run(args):
    p=subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=35,creationflags=flags)
    return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(out)))
threading.Thread(target=server.serve_forever,daemon=True).start()
with socket.socket() as s:
    s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
# Force every listening socket onto loopback and avoid default Stremio ports.
preload=out/'loopback.cjs'
preload.write_text("const net=require('net');const original=net.Server.prototype.listen;net.Server.prototype.listen=function(...args){if(typeof args[0]==='number'){args[0]=args[0]===11470?"+str(port)+":args[0];if(typeof args[1]==='string')args[1]='127.0.0.1';else args.splice(1,0,'127.0.0.1');}return original.apply(this,args);};",encoding='utf-8')
p=None
try:
    report['generateSilentLegalClip']=run([app/'ffmpeg.exe','-hide_banner','-y','-f','lavfi','-i','testsrc=size=160x90:rate=10','-t','3','-an','-c:v','mpeg4',out/'legal-generated.mp4'])
    isolated=out/'isolated-appdata';isolated.mkdir(exist_ok=True)
    (isolated/'server-settings.json').write_text(json.dumps({'transcodeHardwareAccel':False}),encoding='utf-8')
    env=os.environ.copy();env.update(APP_PATH=str(isolated),SETTINGS_PATH=str(isolated),NO_HTTPS_SERVER='1',DISABLE_CACHING='1')
    with (out/'server.log').open('w') as log:
        p=subprocess.Popen([str(app/'stremio-runtime.exe'),'-r',str(preload),str(app/'server.js')],cwd=app,env=env,stdout=log,stderr=log,creationflags=flags)
    for _ in range(20):
        if p.poll() is not None: raise RuntimeError('Stremio runtime exited '+str(p.returncode))
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/settings',timeout=1) as response:
                report['serverSettingsStatus']=response.status
            break
        except Exception: time.sleep(.25)
    destination=f'http://127.0.0.1:{server.server_port}'
    url=f'http://127.0.0.1:{port}/proxy/d='+urllib.parse.quote(destination,safe='')+'/legal-generated.mp4'
    report['decodeThroughStremio']=run([app/'ffmpeg.exe','-hide_banner','-nostdin','-i',url,'-map','0:v:0','-an','-t','3','-f','null','-'])
    media=destination+'/legal-generated.mp4'
    hls=f'http://127.0.0.1:{port}/hlsv2/wgtun-legal-silent/video0.m3u8?mediaURL='+urllib.parse.quote(media,safe='')
    report['decodeHlsThroughStremio']=run([app/'ffmpeg.exe','-hide_banner','-nostdin','-i',hls,'-map','0:v:0','-an','-t','3','-f','null','-'])
    report['passed']=report['decodeThroughStremio']['exit']==0 and 'frame=' in report['decodeThroughStremio']['stderr']
    report['hlsPassed']=report['decodeHlsThroughStremio']['exit']==0 and 'frame=' in report['decodeHlsThroughStremio']['stderr']
except Exception as e: report['error']=str(e)
finally:
    if p is not None and p.poll() is None: p.terminate();p.wait(timeout=8)
    server.shutdown();server.server_close()
    (out/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ['generateSilentLegalClip','decodeThroughStremio','decodeHlsThroughStremio']}))

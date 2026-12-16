"""Real IPv4 HTTP/3 only: no TCP fallback; isolated downloaded Python dependencies."""
import asyncio, json, os, pathlib, socket, sys
baseline_only='--baseline-only' in sys.argv
root=pathlib.Path(__file__).resolve().parents[1]
out=root/'artifacts/admin-runner/continuation-low'
sys.path.insert(0,str(out/'quic-deps'))
import certifi
from aioquic.asyncio.protocol import QuicConnectionProtocol
from aioquic.h3.connection import H3_ALPN,H3Connection
from aioquic.h3.events import HeadersReceived
from aioquic.quic.configuration import QuicConfiguration
from aioquic.quic.connection import QuicConnection
from aioquic.quic.logger import QuicFileLogger
exec(compile((root/'scripts/live-continuation.py').read_text().split("REPORT['before'] = snapshot()")[0],__file__,'exec'))
qlogs=out/'qlogs';qlogs.mkdir(exist_ok=True)
class Client(QuicConnectionProtocol):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.h3=H3Connection(self._quic);self.response=asyncio.get_running_loop().create_future()
    def quic_event_received(self,event):
        for item in self.h3.handle_event(event):
            if isinstance(item,HeadersReceived) and not self.response.done():
                self.response.set_result({k.decode():v.decode() for k,v in item.headers})
async def request(host):
    transport=None; protocol=None
    try:
        ip=socket.gethostbyname(host)
        config=QuicConfiguration(is_client=True,alpn_protocols=H3_ALPN,server_name=host,quic_logger=QuicFileLogger(str(qlogs)))
        config.load_verify_locations(certifi.where())
        transport,protocol=await asyncio.get_running_loop().create_datagram_endpoint(lambda:Client(QuicConnection(configuration=config)),local_addr=('0.0.0.0',0),family=socket.AF_INET)
        protocol.connect((ip,443))
        await asyncio.wait_for(protocol.wait_connected(),8)
        sid=protocol._quic.get_next_available_stream_id()
        protocol.h3.send_headers(sid,[(b':method',b'GET'),(b':scheme',b'https'),(b':authority',host.encode()),(b':path',b'/')],end_stream=True)
        protocol.transmit()
        headers=await asyncio.wait_for(protocol.response,8)
        return {'passed':':status' in headers,'headers':headers,'peer':ip,'protocol':'HTTP/3 over IPv4 UDP/443; TLS certificate verified; no TCP fallback'}
    except Exception as e: return {'passed':False,'error':type(e).__name__+': '+str(e),'protocol':'IPv4 QUIC only; no TCP fallback'}
    finally:
        if protocol is not None:
            protocol.close();await asyncio.sleep(.1)
            # Bounded shutdown may precede QUIC's normal trace finalization.
            (qlogs/(host+'-'+os.urandom(6).hex()+'.qlog')).write_text(json.dumps(config.quic_logger.to_dict()),encoding='utf-8')
        if transport is not None: transport.close()
settings_path=pathlib.Path(os.environ['LOCALAPPDATA'])/'WGTun/settings.json'
original=settings_path.read_bytes()
REPORT['before']=snapshot();REPORT['statusBefore']=backend('status')
try:
    if REPORT['statusBefore'].get('connected'): raise RuntimeError('Existing connection active')
    for profile,name in ([(None,'baseline')] if baseline_only else [(None,'baseline'),(0,'wireguard-warp'),(2,'byedpi'),(3,'zapret')]):
        r=REPORT[name]={}
        if profile is not None:
            settings={'profile':profile,'scope':1,'ruleSchemaVersion':2,'autoConnect':False,'detailedLogs':True,
                      'dpi':{'engine':'byedpi','presetId':'byedpi-standard'},'zapretDpi':{'engine':'zapret','presetId':'zapret-standard'},
                      'rules':[{'type':5,'value':pathlib.Path(sys.executable).name,'enabled':True,'action':0,'protocol':'UDP'}]}
            r['connect']=backend('connect',settings)
        try:
            if profile is None or r['connect'].get('success'):
                r['quic']={host:asyncio.run(request(host)) for host in (['cloudflare-quic.com'] if baseline_only else ['cloudflare-quic.com','discord.com'])}
                if profile is not None: r['logs']=backend('logs')
        finally:
            if profile is not None: r['disconnect']=backend('disconnect')
        (out/('qlog-smoke-results.json' if baseline_only else 'quic-results.json')).write_text(json.dumps(REPORT,indent=2),encoding='utf-8')
finally:
    settings_path.write_bytes(original)
    REPORT['after']=snapshot();REPORT['statusAfter']=backend('status')
    for key in ['routes','dns','service']:
        REPORT[key+'Restored']=sorted(json.dumps(x,sort_keys=True) for x in REPORT['before'][key])==sorted(json.dumps(x,sort_keys=True) for x in REPORT['after'][key])
    (out/('qlog-smoke-results.json' if baseline_only else 'quic-results.json')).write_text(json.dumps(REPORT,indent=2),encoding='utf-8')
print(json.dumps({k:({x:y for x,y in v.items() if x!='logs'} if isinstance(v,dict) else v) for k,v in REPORT.items() if k not in ['before','after']}))

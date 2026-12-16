"""Bounded UDP evidence; restores settings and releases only our host lock."""
import asyncio, hashlib, json, os, pathlib, socket, struct, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts/live-round2'
BACKEND = OUT / 'fresh/backend/WGTun.Service.exe'
FLAGS = subprocess.CREATE_NO_WINDOW
REPORT = {'serviceDeployment': 'Existing installed broker; elevation canceled, fresh deployment blocked',
          'independentCapture': 'Blocked: pktmon access denied; no packet attribution pass claimed'}

def run(args, data=None, timeout=100):
    p = subprocess.run(list(map(str, args)), input=json.dumps(data) if data is not None else None,
                       capture_output=True, text=True, timeout=timeout, creationflags=FLAGS)
    return {'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr}

def backend(action, data=None):
    r = run([BACKEND, action], data)
    try: return json.loads(r['stdout'])
    except ValueError: return r

def snapshot():
    command = "@{routes=@(Get-NetRoute | Select-Object InterfaceIndex,DestinationPrefix,NextHop,RouteMetric);dns=@(Get-DnsClientServerAddress | Select-Object InterfaceIndex,AddressFamily,ServerAddresses);service=@(Get-CimInstance Win32_Service -Filter \"Name='WGTunBroker'\" | Select-Object State,PathName,ProcessId);ipv6=@(Get-NetIPAddress -AddressFamily IPv6 | Select-Object IPAddress,AddressState)} | ConvertTo-Json -Depth 6 -Compress"
    return json.loads(run(['powershell', '-NoProfile', '-Command', command])['stdout'])

def stun(host, family):
    tx = os.urandom(12)
    result = {'host': host, 'family': family, 'transaction': tx.hex()}
    try:
        target = socket.getaddrinfo(host, 3478, family, socket.SOCK_DGRAM)[0][4]
        with socket.socket(family, socket.SOCK_DGRAM) as s:
            s.settimeout(4)
            s.sendto(struct.pack('!HHI', 1, 0, 0x2112a442) + tx, target)
            result.update(local=s.getsockname(), target=target)
            data, peer = s.recvfrom(4096)
            result.update(passed=len(data) >= 20 and data[:2] == b'\x01\x01' and data[4:20] == struct.pack('!I', 0x2112a442) + tx,
                          bytes=len(data), peer=peer)
    except Exception as e: result.update(passed=False, error=type(e).__name__ + ': ' + str(e))
    return result

def save():
    (OUT / 'udp-results.json').write_text(json.dumps(REPORT, indent=2), encoding='utf-8')

def load_quic():
    # Reuse the bounded certificate-verified HTTP/3 implementation only.
    source = (ROOT / 'scripts/live-quic.py').read_text().split('settings_path=')[0]
    context = {'__file__': str(ROOT / 'scripts/live-quic.py'), '__name__': 'round2_quic'}
    exec(compile(source, context['__file__'], 'exec'), context)
    context['qlogs'] = OUT / 'qlogs'
    context['qlogs'].mkdir(exist_ok=True)
    return context['request']

lock = OUT / 'host.lock'
settings_path = pathlib.Path(os.environ['LOCALAPPDATA']) / 'WGTun/settings.json'
original = settings_path.read_bytes() if settings_path.exists() else None
connected_by_us = False
try:
    if (lock / 'owner').read_text().strip() != 'udp-root': raise RuntimeError('Host lock not owned')
    REPORT['before'] = snapshot()
    REPORT['statusBefore'] = backend('status')
    REPORT['freshHashes'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (BACKEND, BACKEND.parent / 'WGTun.Core.dll')}
    REPORT['providersAvailable'] = {'warp': (settings_path.parent / 'warp-profile.dpapi').exists(),
                                    'customWireGuard': (settings_path.parent / 'wireguard.dpapi').exists()}
    if REPORT['statusBefore'].get('connected'): raise RuntimeError('Existing connection active; no changes made')
    request = load_quic()
    for profile, name in [(None, 'baseline'), (0, 'warp'), (1, 'custom-wireguard'), (2, 'byedpi'), (3, 'zapret')]:
        r = REPORT[name] = {}
        if profile == 1 and not REPORT['providersAvailable']['customWireGuard']:
            r['blocked'] = 'No imported custom WireGuard peer/provider'; continue
        try:
            if profile is not None:
                settings = {'profile': profile, 'scope': 1, 'ruleSchemaVersion': 2, 'autoConnect': False, 'detailedLogs': True,
                            'dpi': {'engine': 'byedpi', 'presetId': 'byedpi-standard'},
                            'zapretDpi': {'engine': 'zapret', 'presetId': 'zapret-standard'},
                            'rules': [{'type': 5, 'value': pathlib.Path(sys.executable).name, 'enabled': True, 'action': 0, 'protocol': 'UDP'}]}
                connected_by_us = True
                r['connect'] = backend('connect', settings)
                if not r['connect'].get('success'): continue
            r['ipv4Stun'] = [stun(host, socket.AF_INET) for host in ('stun.cloudflare.com', 'stun.l.google.com')]
            r['ipv6'] = {'blocked': 'No global IPv6/default route; cannot establish IPv6 routing or leak behavior'}
            r['ipv4Quic'] = {host: asyncio.run(request(host)) for host in ('cloudflare-quic.com', 'discord.com')}
            if profile is not None:
                logs = backend('logs')
                (OUT / (name + '-logs.json')).write_text(json.dumps(logs, indent=2), encoding='utf-8')
                r['routingEvidence'] = 'Engine logs only; independent packet attribution blocked, no leak-free pass'
        finally:
            if connected_by_us:
                r['disconnect'] = backend('disconnect'); connected_by_us = False
            if original is not None: settings_path.write_bytes(original)
            elif settings_path.exists(): settings_path.unlink()
            r['after'] = snapshot()
            for key in ('routes', 'dns', 'service'):
                r[key + 'Restored'] = sorted(json.dumps(x, sort_keys=True) for x in REPORT['before'][key]) == sorted(json.dumps(x, sort_keys=True) for x in r['after'][key])
            save()
except Exception as e:
    REPORT['error'] = type(e).__name__ + ': ' + str(e)
finally:
    try:
        if connected_by_us: REPORT['finalDisconnect'] = backend('disconnect')
        if original is not None: settings_path.write_bytes(original)
        elif settings_path.exists(): settings_path.unlink()
        REPORT['after'] = snapshot(); REPORT['statusAfter'] = backend('status')
        REPORT['settingsRestored'] = original == (settings_path.read_bytes() if settings_path.exists() else None)
        save()
        (OUT / 'readiness.json').write_text(json.dumps({'adminFunctional': False, 'reason': 'Ping timeout; RunAs canceled (Windows 1223)', 'freshServiceInstalled': False, 'service': REPORT['after']['service'], 'status': REPORT['statusAfter'], 'baseline': REPORT['after']}, indent=2), encoding='utf-8')
    finally:
        if (lock / 'owner').exists() and (lock / 'owner').read_text().strip() == 'udp-root':
            (lock / 'owner').unlink(); lock.rmdir()
            with (OUT / 'coordination.md').open('a', encoding='utf-8') as f:
                f.write('\nUDP phase released host in finally. Admin NOT functional (Ping timeout, elevation canceled); existing broker retained, no fresh deployment. See readiness.json and udp-results.json. Native app reports are independent and not counted as UDP completion.\n')
print(json.dumps({'done': True, 'adminFunctional': False, 'settingsRestored': REPORT.get('settingsRestored'), 'statusAfter': REPORT.get('statusAfter')}))

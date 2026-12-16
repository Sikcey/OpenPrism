"""Quiet, bounded live probes; never installs, elevates or changes user settings."""
import ctypes, hashlib, json, os, pathlib, socket, struct, subprocess, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts/admin-runner/continuation-low'
OUT.mkdir(exist_ok=True)
EXE = ROOT / 'artifacts/live-validation-build/WGTun.exe'
BACKEND = EXE.parent / 'backend/WGTun.Service.exe'
REPORT = {}
FLAGS = subprocess.CREATE_NO_WINDOW

def run(args, data=None, timeout=45):
    p = subprocess.run(list(map(str, args)), input=json.dumps(data) if data is not None else None,
                       capture_output=True, text=True, timeout=timeout, creationflags=FLAGS)
    return {'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr}

def backend(action, data=None, timeout=45):
    r = run([BACKEND, action], data, timeout)
    try: return json.loads(r['stdout'])
    except ValueError: return r

def snapshot():
    script = "@{routes=@(Get-NetRoute | Select-Object InterfaceIndex,DestinationPrefix,NextHop,RouteMetric);dns=@(Get-DnsClientServerAddress | Select-Object InterfaceIndex,AddressFamily,ServerAddresses);service=@(Get-CimInstance Win32_Service -Filter \"Name='WGTunBroker'\" | Select-Object State,PathName,ProcessId)} | ConvertTo-Json -Depth 6 -Compress"
    return json.loads(run(['powershell', '-NoProfile', '-Command', script])['stdout'])

def stun():
    """Non-DNS UDP: require a matching RFC5389 binding response transaction."""
    tx = os.urandom(12)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(6)
        s.sendto(struct.pack('!HHI', 1, 0, 0x2112a442) + tx, ('stun.cloudflare.com', 3478))
        data, peer = s.recvfrom(4096)
        return {'passed': len(data) >= 20 and data[:2] == b'\x01\x01' and data[4:20] == struct.pack('!I', 0x2112a442) + tx, 'bytes': len(data), 'peer': peer}

def probe_stun():
    try: return stun()
    except Exception as e: return {'passed': False, 'error': str(e)}

def socks_udp(port):
    with socket.create_connection(('127.0.0.1', port), 4) as c:
        c.settimeout(6)
        c.sendall(b'\x05\x01\x00')
        assert c.recv(2) == b'\x05\x00'
        c.sendall(b'\x05\x03\x00\x01' + b'\x00' * 6)
        r = c.recv(64)
        assert len(r) >= 10 and r[1] == 0, r.hex()
        host, relayport = socket.inet_ntoa(r[4:8]), struct.unpack('!H', r[8:10])[0]
        if host == '0.0.0.0': host = '127.0.0.1'
        tx = os.urandom(2)
        dns = tx + b'\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00\x07example\x03com\x00\x00\x01\x00\x01'
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as u:
            u.settimeout(6)
            u.sendto(b'\x00\x00\x00\x01' + socket.inet_aton('1.1.1.1') + struct.pack('!H', 53) + dns, (host, relayport))
            reply, peer = u.recvfrom(4096)
            return {'passed': len(reply) > 22 and reply[10:12] == tx and bool(reply[12] & 128), 'bytes': len(reply), 'relay': peer}

def save():
    (OUT / 'results.json').write_text(json.dumps(REPORT, indent=2), encoding='utf-8')

REPORT['before'] = snapshot()
settings_path = pathlib.Path(os.environ['LOCALAPPDATA']) / 'WGTun/settings.json'
original_settings = settings_path.read_bytes() if settings_path.exists() else None
REPORT['statusBefore'] = backend('status')
REPORT['freshExe'] = {'path': str(EXE), 'sha256': hashlib.sha256(EXE.read_bytes()).hexdigest(), 'bytes': EXE.stat().st_size}
REPORT['baselineHttps'] = {host: run(['curl.exe', '--noproxy', '*', '--max-time', '10', '-I', 'https://' + host]) for host in ['example.com', 'discord.com']}
REPORT['baselineUdpStun'] = probe_stun()
save()
try:
    if REPORT['statusBefore'].get('connected'):
        raise RuntimeError('Existing connection active: refusing overlapping tests')
    for profile, engine, preset in [(2, 'byedpi', 'byedpi-standard'), (3, 'zapret', 'zapret-standard')]:
        settings = {'profile': profile, 'scope': 1, 'ruleSchemaVersion': 2, 'autoConnect': False, 'detailedLogs': True,
                    'dpi': {'engine': engine, 'presetId': preset}, 'zapretDpi': {'engine': engine, 'presetId': preset},
                    'rules': [{'type': 5, 'value': 'curl.exe', 'enabled': True, 'action': 0, 'protocol': 'TCP + UDP'},
                              {'type': 5, 'value': pathlib.Path(os.sys.executable).name, 'enabled': True, 'action': 0, 'protocol': 'UDP'}]}
        result = REPORT[engine] = {'connect': backend('connect', settings)}
        try:
            if result['connect'].get('success'):
                result['https'] = {host: run(['curl.exe', '--noproxy', '*', '--max-time', '10', '-I', 'https://' + host]) for host in ['example.com', 'discord.com']}
                result['udpStun'] = probe_stun()
                result['during'] = snapshot()
                result['logs'] = backend('logs')
        finally:
            result['disconnect'] = backend('disconnect')
            save()
    REPORT['recoverySimulationInstalledBroker'] = backend('verify-recovery', timeout=100)
except Exception as e:
    REPORT['error'] = str(e)
finally:
    if original_settings is not None:
        settings_path.write_bytes(original_settings)
    elif settings_path.exists():
        settings_path.unlink()
    REPORT['after'] = snapshot()
    REPORT['statusAfter'] = backend('status')
    for key in ['routes', 'dns', 'service']:
        REPORT[key + 'Restored'] = sorted(map(lambda x: json.dumps(x, sort_keys=True), REPORT['before'][key])) == sorted(map(lambda x: json.dumps(x, sort_keys=True), REPORT['after'][key]))
    save()

# Native ByeDPI SOCKS5 UDP, independent of capture, scoped owned process only.
with socket.socket() as reservation:
    reservation.bind(('127.0.0.1', 0)); port = reservation.getsockname()[1]
p = subprocess.Popen([str(ROOT / 'dependencies/byedpi/ciadpi.exe'), '--ip', '127.0.0.1', '--port', str(port), '--tlsrec', '1'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=FLAGS)
try:
    time.sleep(.5)
    REPORT['nativeByeDpiUdpDns'] = socks_udp(port)
    REPORT['nativeByeDpiHttps'] = run(['curl.exe', '--noproxy', '', '--proxy', f'socks5h://127.0.0.1:{port}', '--max-time', '10', '-I', 'https://example.com'])
except Exception as e: REPORT['nativeByeDpiUdpError'] = str(e)
finally:
    p.terminate(); p.wait(timeout=5)
    save()
print(json.dumps({k: v for k, v in REPORT.items() if k not in ['before', 'after', 'byedpi', 'zapret', 'baselineHttps']}, ensure_ascii=True))

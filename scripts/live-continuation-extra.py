"""Additional bounded probes using shared quiet helpers, without rerunning prior tests."""
exec(compile((__import__('pathlib').Path(__file__).with_name('live-continuation.py')).read_text().split("REPORT['before'] = snapshot()")[0], __file__, 'exec'))
settings_path = pathlib.Path(os.environ['LOCALAPPDATA']) / 'WGTun/settings.json'
original = settings_path.read_bytes()
REPORT['before'] = snapshot()
REPORT['statusBefore'] = backend('status')
try:
    if REPORT['statusBefore'].get('connected'): raise RuntimeError('Existing connection active')
    for profile, name, engine in [(0, 'wireguard-warp', 'byedpi'), (2, 'byedpi-edge', 'byedpi'), (3, 'zapret-edge', 'zapret')]:
        settings = {'profile': profile, 'scope': 1, 'ruleSchemaVersion': 2, 'autoConnect': False, 'detailedLogs': True,
                    'dpi': {'engine': engine, 'presetId': engine + '-standard'}, 'zapretDpi': {'engine': 'zapret', 'presetId': 'zapret-standard'},
                    'rules': [{'type': 5, 'value': x, 'enabled': True, 'action': 0, 'protocol': 'TCP + UDP'} for x in ['curl.exe', 'python.exe', 'msedge.exe']]}
        # Isolated Edge only: folder selection would capture existing user sessions too.
        # Process-name selection also affects new flows of existing Edge sessions; skip
        # capture for Edge if any ordinary Edge instance is running.
        if name.endswith('edge'):
            running = json.loads(run(['powershell','-NoProfile','-Command',"@(Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Select-Object -ExpandProperty ProcessId) | ConvertTo-Json -Compress"])['stdout'] or '[]')
            if running:
                REPORT[name] = {'unverified': 'Existing user Edge processes: avoid altering their sessions; explicit SOCKS isolated profile tested below instead.'}
                continue
        result = REPORT[name] = {'connect': backend('connect', settings)}
        try:
            if result['connect'].get('success'):
                result['udpStun'] = probe_stun()
                result['https'] = run(['curl.exe','--noproxy','*','--max-time','10','-I','https://example.com'])
        finally: result['disconnect'] = backend('disconnect')
finally:
    settings_path.write_bytes(original)
    REPORT['after'] = snapshot()
    REPORT['statusAfter'] = backend('status')
    for key in ['routes','dns','service']:
        REPORT[key+'Restored'] = sorted(json.dumps(x,sort_keys=True) for x in REPORT['before'][key]) == sorted(json.dumps(x,sort_keys=True) for x in REPORT['after'][key])
    (OUT/'extra-results.json').write_text(json.dumps(REPORT,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in REPORT.items() if k not in ['before','after']}))

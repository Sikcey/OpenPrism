"""Fresh package lifecycle staging and isolated muted Edge via native ByeDPI."""
import hashlib, json, os, pathlib, socket, subprocess, tempfile, time, uuid
root = pathlib.Path(__file__).resolve().parents[1]
out = root / 'artifacts/admin-runner/continuation-low'
report = {}
def run(args, timeout=100):
    p = subprocess.run(list(map(str,args)), capture_output=True, text=True, timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW)
    return {'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
package = root / 'artifacts/live-validation-build'
stage = pathlib.Path(tempfile.gettempdir()) / ('OpenPrism-Fixture-live-' + uuid.uuid4().hex) / 'installed'
base = ['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File']
report['stagePath'] = str(stage)
report['validate'] = run(base + [root/'scripts/install-openprism.ps1','-PackageDirectory',package,'-InstallDirectory',stage,'-DevelopmentPackage','-ValidateOnly'])
report['stageInstall'] = run(base + [root/'scripts/install-openprism.ps1','-PackageDirectory',package,'-InstallDirectory',stage,'-DevelopmentPackage','-Fixture'])
if report['stageInstall']['exit'] == 0:
    report['freshExeIdentical'] = hashlib.sha256((stage/'WGTun.exe').read_bytes()).digest() == hashlib.sha256((package/'WGTun.exe').read_bytes()).digest()
    (stage/'foreign.txt').write_text('preserve')
    report['stageUninstall'] = run(base + [stage/'uninstall-openprism.ps1','-InstallDirectory',stage,'-Fixture'])
    report['ownedExeRemoved'] = not (stage/'WGTun.exe').exists()
    report['foreignPreserved'] = (stage/'foreign.txt').read_text() == 'preserve'
report['stageLimits'] = 'Real fresh payload and installer scripts, fixture switches skip services/registry/UI. Not a real system install/uninstall.'
(out/'staging-edge.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
with socket.socket() as s:
    s.bind(('127.0.0.1',0)); port = s.getsockname()[1]
p = subprocess.Popen([str(root/'dependencies/byedpi/ciadpi.exe'),'--ip','127.0.0.1','--port',str(port),'--tlsrec','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
try:
    time.sleep(.5)
    report['isolatedEdgeByeDpiTcp'] = run(['python',root/'scripts/test-edge-discord.py','--phase','continuation-native-byedpi-tcp','--disable-quic','--socks-port',str(port)],timeout=55)
finally:
    p.terminate(); p.wait(timeout=5)
    (out/'staging-edge.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))

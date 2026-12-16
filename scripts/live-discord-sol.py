"""Observe installed Discord without changing an existing network connection."""
import json, os, pathlib, subprocess, sys, time
root = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'artifacts/live-round2/python-deps'))
from pycaw.pycaw import AudioUtilities
from pywinauto import Application, mouse
from PIL import ImageGrab
out = root/'artifacts/live-round2/discord-sol'
out.mkdir(exist_ok=True)
lock = root/'artifacts/live-round2/host.lock'
# Old lock is retained: no network or shared desktop mutation without ownership.
if lock.exists():
    raise SystemExit('Host lock still owned; refusing desktop input or launch')
lock.mkdir()
(lock/'owner').write_text('discord-sol')
volume = AudioUtilities.GetSpeakers().EndpointVolume
original = volume.GetMute()
report = {'muteBefore': original}
try:
    volume.SetMute(1, None)
    assert volume.GetMute() == 1
    executables = sorted((pathlib.Path(os.environ['LOCALAPPDATA'])/'Discord').glob('app-*/Discord.exe'))
    assert executables, 'Discord installation missing'
    p = subprocess.Popen([str(executables[-1])])
    report['launcherPid'] = p.pid
    time.sleep(12)
    from pywinauto import Desktop
    windows = [w for w in Desktop(backend='win32').windows() if 'discord' in w.window_text().lower()]
    report['windows'] = [{'pid':w.process_id(),'title':w.window_text()} for w in windows]
    if windows:
        Application(backend='win32').connect(process=windows[0].process_id()).top_window().set_focus()
    ImageGrab.grab().save(out/'native.png')
    report['mutedDuringObservation'] = volume.GetMute() == 1
    cmd = "Get-CimInstance Win32_Process -Filter \"Name='Discord.exe'\" | Select-Object ProcessId,ParentProcessId,ExecutablePath | ConvertTo-Json -Compress"
    report['processes'] = subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,text=True).stdout
    cmd = "$ids=@(Get-Process Discord -ErrorAction SilentlyContinue).Id; Get-NetTCPConnection | Where-Object OwningProcess -in $ids | Select-Object OwningProcess,RemoteAddress,RemotePort,State | ConvertTo-Json -Compress"
    report['tcp'] = subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,text=True).stdout
finally:
    volume.SetMute(original,None)
    report['muteRestored'] = volume.GetMute() == original
    (out/'observation.json').write_text(json.dumps(report,indent=2))
    if (lock/'owner').read_text() == 'discord-sol':
        (lock/'owner').unlink()
        lock.rmdir()

"""Desktop inspection and reversible endpoint mute for bounded Stremio tests."""
import sys,pathlib,json,ctypes,time
root=pathlib.Path(__file__).resolve().parents[1];out=root/'artifacts/live-round2/stremio-sol'
sys.path.insert(0,str(root/'artifacts/live-round2/python-deps'))
from pycaw.pycaw import AudioUtilities
from PIL import ImageGrab
from pywinauto import Desktop
volume=AudioUtilities.GetSpeakers().EndpointVolume
if sys.argv[1]=='inspect':
 windows=Desktop(backend='uia').windows(title_re='.*Stremio.*')
 for win in windows:
  win.set_focus();time.sleep(.5)
  (out/'uia.txt').write_text(win.print_control_identifiers() or '',encoding='utf-8')
 ImageGrab.grab().save(str(out/'stremio.png'))
 print('mute',volume.GetMute())
elif sys.argv[1]=='mute':
 (out/'audio-before.json').write_text(json.dumps({'mute':volume.GetMute()}))
 volume.SetMute(1,None);assert volume.GetMute()==1
 print('verified endpoint muted')
elif sys.argv[1]=='restore':
 volume.SetMute(json.loads((out/'audio-before.json').read_text())['mute'],None)
 print('audio restored',volume.GetMute())

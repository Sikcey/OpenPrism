"""Read-only desktop/session capability probe; never changes desktop security."""
import ctypes as c, json, os, pathlib, subprocess
from ctypes import wintypes as w
u=c.WinDLL('user32',use_last_error=True); k=c.WinDLL('kernel32',use_last_error=True)
u.GetProcessWindowStation.restype=w.HANDLE; u.GetThreadDesktop.restype=w.HANDLE
u.OpenInputDesktop.argtypes=[w.DWORD,w.BOOL,w.DWORD];u.OpenInputDesktop.restype=w.HANDLE
u.GetUserObjectInformationW.argtypes=[w.HANDLE,c.c_int,w.LPVOID,w.DWORD,c.POINTER(w.DWORD)]
def name(h):
 b=c.create_unicode_buffer(256);n=w.DWORD()
 ok=u.GetUserObjectInformationW(h,2,b,c.sizeof(b),c.byref(n))
 return {'handle':h,'name':b.value,'ok':bool(ok),'error':c.get_last_error() if not ok else 0}
r={'pid':os.getpid(),'windowStation':name(u.GetProcessWindowStation()),'threadDesktop':name(u.GetThreadDesktop(k.GetCurrentThreadId())),'foreground':u.GetForegroundWindow()}
sid=w.DWORD();k.ProcessIdToSessionId(os.getpid(),c.byref(sid));r['sessionId']=sid.value
r['inputDesktop']={}
for rights in [1,0x40,0x100,0x101]:
 c.set_last_error(0);h=u.OpenInputDesktop(0,False,rights)
 r['inputDesktop'][hex(rights)]={'handle':h,'error':c.get_last_error(),'object':name(h) if h else None}
 if h:u.CloseDesktop(w.HANDLE(h))
windows=[]
@c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
def visit(hwnd,_):
 b=c.create_unicode_buffer(1024);u.GetWindowTextW(hwnd,b,1024)
 if 'stremio' in b.value.lower():
  pid=w.DWORD();u.GetWindowThreadProcessId(hwnd,c.byref(pid));windows.append({'hwnd':hwnd,'title':b.value,'pid':pid.value,'visible':bool(u.IsWindowVisible(hwnd))})
 return True
u.EnumWindows(visit,0);r['stremioWindows']=windows
out=pathlib.Path(__file__).resolve().parents[1]/'artifacts/live-round2/stremio-sol';out.mkdir(exist_ok=True)
(out/'session.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))

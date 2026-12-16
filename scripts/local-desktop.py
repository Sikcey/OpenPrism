"""Local interactive-session desktop CLI. No listener or remote transport."""
import argparse
import ctypes
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'artifacts/live-round2/python-deps'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['status', 'screenshot', 'move', 'click', 'keys', 'windows', 'focus'])
    parser.add_argument('--output')
    parser.add_argument('--x', type=int)
    parser.add_argument('--y', type=int)
    parser.add_argument('--keys')
    parser.add_argument('--pid', type=int)
    parser.add_argument('--owner', default='discord-sol')
    args = parser.parse_args()
    if args.action in {'move', 'click', 'keys', 'focus'}:
        lock = ROOT / 'artifacts/live-round2/host.lock/owner'
        if not lock.exists() or lock.read_text().strip() != args.owner:
            parser.error('Desktop input requires the matching host.lock owner')
    if args.action == 'status':
        from ctypes import wintypes
        session = wintypes.DWORD()
        ctypes.windll.kernel32.ProcessIdToSessionId(ctypes.windll.kernel32.GetCurrentProcessId(), ctypes.byref(session))
        print(json.dumps({'sessionId': session.value, 'foreground': ctypes.windll.user32.GetForegroundWindow()}))
    elif args.action == 'screenshot':
        if not args.output:
            parser.error('--output required')
        from PIL import ImageGrab
        ImageGrab.grab().save(args.output)
        print(json.dumps({'saved': str(pathlib.Path(args.output).resolve())}))
    elif args.action == 'windows':
        from pywinauto import Desktop
        print(json.dumps([{'handle': w.handle, 'title': w.window_text(), 'pid': w.process_id()} for w in Desktop(backend='win32').windows()]))
    elif args.action == 'focus':
        if args.pid is None:
            parser.error('--pid required')
        from pywinauto import Application
        Application(backend='win32').connect(process=args.pid).top_window().set_focus()
    elif args.action == 'keys':
        if not args.keys:
            parser.error('--keys required')
        from pywinauto.keyboard import send_keys
        send_keys(args.keys)
    else:
        if args.x is None or args.y is None:
            parser.error('--x and --y required')
        from pywinauto import mouse
        getattr(mouse, args.action)(coords=(args.x, args.y))


if __name__ == '__main__':
    main()

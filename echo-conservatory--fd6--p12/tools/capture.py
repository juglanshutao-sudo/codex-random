"""Capture the running CLI from an Xfce terminal on a private X11 display.

Optional evidence tool. Requires xfce4-terminal, xwininfo, ImageMagick import,
libX11, libXtst and an X server. Run from the project root with DISPLAY set.
"""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time


def key(display, name):
    code = x11.XKeysymToKeycode(display, x11.XStringToKeysym(name.encode()))
    if not code:
        raise RuntimeError(f'Key unavailable: {name}')
    for down in (1, 0):
        xt.XTestFakeKeyEvent(display, code, down, 0)
    x11.XSync(display, 0)


def capture(label, geometry, room, commands, color=True):
    with tempfile.TemporaryDirectory() as config:
        env = dict(os.environ, XDG_CONFIG_HOME=config, XDG_CACHE_HOME=config, NO_AT_BRIDGE='1')
        if color:
            env.pop('NO_COLOR',None)
        else:
            env['NO_COLOR'] = '1'
        # No shell command string. Launch the same entry point a player uses.
        args = ['xfce4-terminal','--disable-server','--hide-scrollbar','--hide-menubar',
                '--hide-toolbar','--hide-borders',f'--geometry={geometry}+0+0','--font=DejaVu Sans Mono 13',
                '--color-bg=#182423','--color-text=#e0e6d8','--title=Echo Capture',
                '--dynamic-title-mode=none','-x','python3','game.py','--room',room]
        proc = subprocess.Popen(args,env=env)
        try:
            for _ in range(100):
                tree = subprocess.check_output(['xwininfo','-root','-tree'],text=True)
                match = re.search(r'(0x[0-9a-f]+) "Echo Capture"',tree)
                if match:
                    break
                if proc.poll() is not None:
                    raise RuntimeError('Terminal exited early.')
                time.sleep(.1)
            else:
                raise RuntimeError('Terminal did not appear.')
            win = int(match.group(1),16)
            x11.XSetInputFocus(d,win,2,0)
            x11.XSync(d,0)
            time.sleep(.5)
            for cmd in commands:
                for ch in cmd:
                    key(d,'space' if ch==' ' else ch)
                key(d,'Return')
                time.sleep(.14)
            dest = Path('evidence') / f'{label}.png'
            subprocess.run(['import','-display',os.environ['DISPLAY'],'-window',hex(win),str(dest)],check=True)
            return dict(file=dest.name,terminal=geometry,color=color,room=room,actions=commands,
                        sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
        finally:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == '__main__':
    x11, xt = C.CDLL('libX11.so.6'), C.CDLL('libXtst.so.6')
    x11.XOpenDisplay.argtypes = [C.c_char_p]
    x11.XOpenDisplay.restype = C.c_void_p
    d = C.c_void_p(x11.XOpenDisplay(None))
    if not d:
        raise SystemExit('Set DISPLAY to an available private X11 display.')
    x11.XStringToKeysym.argtypes = [C.c_char_p]
    x11.XStringToKeysym.restype = C.c_ulong
    x11.XKeysymToKeycode.argtypes = [C.c_void_p,C.c_ulong]
    x11.XSetInputFocus.argtypes = [C.c_void_p,C.c_ulong,C.c_int,C.c_ulong]
    campaign = []
    for i,tape in enumerate(json.loads(Path('evidence/restoration.json').read_text())['tapes']):
        if i:
            campaign.append('next')
        campaign.extend(tape)
    records = [
        capture('field-forecast','69x26','narrows',['look 2']),
        capture('pocket-echo','39x26','silt',['1','look wait'],False),
        capture('canopy-restored','75x29','threshold',campaign),
    ]
    Path('evidence/capture.json').write_text(json.dumps(records,indent=2)+'\n')

"""Exercise the actual POSIX terminal, not a simulated key parser."""
import fcntl
import json
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import sys
import termios
import time
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from shutterwatch.storage import load


def main():
    (ROOT/'evidence').mkdir(exist_ok=True)
    (ROOT/'.runs').mkdir(exist_ok=True)
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 80, 0, 0))
    process = subprocess.Popen([sys.executable, '-m', 'shutterwatch', '--keys', '--new', '--no-save', '--plain'],
                               stdin=slave, stdout=slave, stderr=slave, cwd=ROOT, close_fds=True)
    os.close(slave)
    chunks = []
    def until(marker, timeout=8):
        marker = marker.encode()
        block = b''
        deadline = time.monotonic()+timeout
        while time.monotonic() < deadline:
            if select.select([master], [], [], .1)[0]:
                try:
                    data = os.read(master, 65536)
                except OSError:
                    break
                if not data:
                    break
                block += data
                chunks.append(data)
                if marker in block:
                    return block
        raise AssertionError(f'PTY did not emit {marker!r}; tail={block[-400:]!r}')
    try:
        until('Q保存退出')
        os.write(master, b'd'); until('(3,8)')
        os.write(master, b'c'); until(' walk ')
        os.write(master, b'\x1b[C'); until('(4,8)')
        os.write(master, b':'); until('命令> ')
        os.write(master, b'save .runs/key-session.json\n'); until('按任意键返回')
        os.write(master, b' '); until('Q保存退出')
        os.write(master, b'?'); until('按任意键返回')
        os.write(master, b' '); until('Q保存退出')
        os.write(master, b'q')
        process.wait(timeout=8)
        while select.select([master], [], [], .1)[0]:
            try:
                data = os.read(master, 65536)
            except OSError:
                break
            if not data:
                break
            chunks.append(data)
        s = load(ROOT/'.runs/key-session.json')
        assert s.world['player'] == [4, 8], s.world['player']
        assert s.world['tick'] == 5, s.world['tick']
        assert s.world['stance'] == 'walk', s.world['stance']
        assert process.returncode == 0, process.returncode
        result = dict(status='passed', transport='real POSIX PTY', terminal={'columns':80,'rows':40},
                      inputs=['d','c','RIGHT ARROW',':save .runs/key-session.json','SPACE','?','SPACE','q'],
                      player=s.world['player'], tick=s.world['tick'], stance=s.world['stance'],
                      saved_actions=len(s.history), digest=s.digest(), exit_code=process.returncode)
        (ROOT/'evidence/keyboard-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
        print(json.dumps(result, ensure_ascii=False))
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=5)
        os.close(master)
        (ROOT/'evidence/key-session.ans').write_bytes(b''.join(chunks))

if __name__ == '__main__':
    main()

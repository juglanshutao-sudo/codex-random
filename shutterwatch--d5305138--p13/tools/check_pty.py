"""Exercise actual POSIX terminal input, restart and dated cooperation intel.

Every .ans file contains bytes received from a real subprocess attached to a PTY.
Text/PNG previews are renders of those bytes, not desktop screenshots.
"""
import argparse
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

PROMPT = 'Q保存退出'


class Terminal:
    def __init__(self, arguments, transcript):
        self.master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 80, 0, 0))
        self.process = subprocess.Popen([sys.executable, '-m', 'shutterwatch']+list(map(str, arguments)),
            stdin=slave, stdout=slave, stderr=slave, cwd=ROOT, close_fds=True)
        os.close(slave)
        self.chunks, self.inputs, self.transcript = [], [], transcript

    def until(self, marker, timeout=12):
        marker = marker.encode()
        block, deadline = b'', time.monotonic()+timeout
        while time.monotonic() < deadline:
            if select.select([self.master], [], [], .1)[0]:
                try:
                    data = os.read(self.master, 65536)
                except OSError:
                    break
                if not data:
                    break
                block += data
                self.chunks.append(data)
                if marker in block:
                    return block
        raise AssertionError(f'PTY did not emit {marker!r}; tail={block[-500:]!r}')

    def key(self, raw, marker=PROMPT, label=None):
        self.inputs.append(label or raw.decode('utf-8', 'replace'))
        os.write(self.master, raw)
        return self.until(marker)

    def command(self, text, information=False):
        self.key(b':', '命令> ')
        result = self.key((text+'\n').encode(), '按任意键返回' if information else PROMPT, text)
        if information:
            self.key(b' ')
        return result

    def quit(self):
        self.inputs.append('q')
        os.write(self.master, b'q')
        self.process.wait(timeout=12)
        while select.select([self.master], [], [], .1)[0]:
            try:
                data = os.read(self.master, 65536)
            except OSError:
                break
            if not data:
                break
            self.chunks.append(data)
        assert self.process.returncode == 0, self.process.returncode

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=5)
        os.close(self.master)
        self.transcript.write_bytes(b''.join(self.chunks))


def screen(block, path):
    text = block.decode('utf-8', 'replace').replace('\r', '')
    text = text.split('\x1b[2J\x1b[H')[-1]
    path.write_text(text, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT/'evidence/v3')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    temporary = ROOT/'.runs/v3/pty'
    temporary.mkdir(parents=True, exist_ok=True)
    saved = temporary/'tutorial.json'
    result = dict(transport='real POSIX PTY', terminal={'columns':80,'rows':40}, cases=[])

    term = Terminal(['--keys','--new','--save',saved,'--plain'], output/'key-session.ans')
    try:
        screen(term.until(PROMPT), output/'terminal-preview.txt')
        term.key(b'd')
        term.key(b'c')
        term.key(b'\x1b[C', label='RIGHT ARROW')
        intermediate = load(saved)
        assert intermediate.world['player']==[4,8] and intermediate.world['tick']==5
        for key in (b'd',b'd',b'w',b'w'):
            term.key(key)
        lamp_frame = term.key(b'e')
        assert '灯已熄灭' in lamp_frame.decode()
        assert 'use lamp0 关闭' not in lamp_frame.decode()
        screen(lamp_frame, output/'lamp-fixed-preview.txt')
        term.command(f'save {saved}', information=True)
        term.key(b'?', '按任意键返回')
        term.key(b' ')
        term.quit()
        s = load(saved)
        assert s.world['player']==[6,6] and s.world['tick']==14 and s.world['stance']=='walk'
        result['cases'].append(dict(name='keys-light-save-help',inputs=term.inputs,
            player=s.world['player'],tick=s.world['tick'],digest=s.digest(),exit_code=term.process.returncode))
    finally:
        term.close()

    term = Terminal(['--keys','--save',saved,'--plain'], output/'key-reopen.ans')
    try:
        resumed = term.until(PROMPT)
        assert '灯已熄灭' in resumed.decode() and '(6,6)' in resumed.decode()
        term.quit()
        restored = load(saved)
        assert restored.digest()==s.digest()
        result['cases'].append(dict(name='fresh-process-reopen',identical_digest=True,exit_code=term.process.returncode))
    finally:
        term.close()

    commands = [line for line in (ROOT/'examples/cooperation-capture.commands').read_text().splitlines()
                if line and not line.startswith('#')]
    cut = commands.index('throw 18 6')+1+6
    prefix = temporary/'case-prefix.commands'
    prefix.write_text('\n'.join(commands[:cut])+'\n')
    case_save, replay = temporary/'case.json', temporary/'case-replay.json'
    preparation = [sys.executable,'-m','shutterwatch','--practice','4','--new','--hub','--save',str(case_save),
                   '--plain','--quiet','--script',str(prefix),'--expect','active']
    completed = subprocess.run(preparation,cwd=ROOT,text=True,capture_output=True)
    (output/'key-case-preparation.txt').write_text('$ '+' '.join(preparation)+'\n'+completed.stdout+completed.stderr)
    assert completed.returncode==0, completed.stderr
    term = Terminal(['--keys','--save',case_save,'--plain'], output/'key-cooperation.ans')
    try:
        watched = term.until(PROMPT)
        assert '外围观察' in watched.decode()
        screen(watched, output/'cooperation-preview.txt')
        heard = term.command('intel', information=True)
        assert '(20,6)' in heard.decode() and 't175' in heard.decode()
        aged = term.command('wait 2')
        assert '(15,8)' in aged.decode()
        screen(aged, output/'aged-preview.txt')
        heard = term.command('intel', information=True)
        assert '(15,8)' in heard.decode()
        term.command(f'export {replay}', information=True)
        term.quit()
        current = load(case_save)
        b = current.world['guards'][1]
        assert current.world['tick']==165 and b['post']==[15,8] and b['phase']=='aged'
        result['cases'].append(dict(name='dated-cooperation-intel',inputs=term.inputs,tick=165,
            post=b['post'],phase=b['phase'],digest=current.digest(),exit_code=term.process.returncode))
    finally:
        term.close()

    term = Terminal(['replay',replay,'--watch','--frame',str(cut),'--plain'], output/'key-replay.ans')
    try:
        term.until('Q退出')
        term.key(b'\x1b[C', 'Q退出', 'RIGHT ARROW')
        returned = term.key(b'\x1b[D', 'Q退出', 'LEFT ARROW')
        assert f'回放 {cut}/' in returned.decode()
        term.quit()
        result['cases'].append(dict(name='replay-forward-back',frame=cut,inputs=term.inputs,
            exit_code=term.process.returncode))
    finally:
        term.close()
    result['status'] = 'passed'
    (output/'keyboard-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()

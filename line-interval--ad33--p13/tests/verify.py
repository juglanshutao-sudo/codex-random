"""Independent tool comparison, using only normal CLI entry points."""
import argparse
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLI = str(ROOT / 'line_interval.py')


def run(*args, cwd=ROOT, stdin=None):
    p = subprocess.run(args, input=stdin, cwd=cwd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"{args[0]} returned {p.returncode}: {p.stderr}")
    return p.stdout, p.stderr


def read_llvm(raw):
    unit = None
    seq = 0
    rows = []
    for line in raw.splitlines():
        m = re.match(r'debug_line\[(0x[0-9a-fA-F]+)\]', line)
        if m:
            unit, seq = int(m[1],16), 0
        if not line.startswith('0x'):
            continue
        addr, lineno, column, file_id, isa, discr, op_index, *flags = line.split()
        assert int(op_index) == 0
        row = dict(unit=unit, sequence=seq, address=int(addr,16), line=int(lineno),
                   column=int(column), file=int(file_id), isa=int(isa), discriminator=int(discr))
        for flag in ['is_stmt','basic_block','prologue_end','epilogue_begin','end_sequence']:
            row[flag] = flag in flags
        rows.append(row)
        if row['end_sequence']:
            seq += 1
    return rows


def check(out, work, label, edge=False):
    raw, _ = run('llvm-dwarfdump', '--debug-line', label, cwd=work)
    (out/f'{label}.llvm.txt').write_text(raw)
    expected = read_llvm(raw)
    own, _ = run(sys.executable, '-B', CLI, 'rows', label, cwd=work)
    (out/f'{label}.rows.jsonl').write_text(own)
    rows = [json.loads(line) for line in own.splitlines()]
    assert len(rows) == len(expected) and rows, (label,len(rows),len(expected))
    for n,(want, got) in enumerate(zip(expected, rows)):
        assert want == {k:got[k] for k in want}, (label,n,want,got)
    probes = {r['address'] for r in expected}
    spans = []
    for a,b in zip(expected,expected[1:]):
        lo,hi = a['address'],b['address']
        if not a['end_sequence'] and lo < hi:
            probes.update([lo,hi-1,hi])
            spans.append((lo,hi,a))
    probes.add(min(probes)-1)
    if edge:
        probes.update(range(0x401000,0x40100d))
    probes = sorted(probes)
    words = '\n'.join(map(hex,probes))+'\n'
    ans, _ = run(sys.executable, '-B', CLI, 'query', label, cwd=work, stdin=words)
    (out/f'{label}.queries.jsonl').write_text(ans)
    results = [json.loads(line) for line in ans.splitlines()]
    assert len(results) == len(probes)
    gnu, diagnostics = run('addr2line','-e',label,cwd=work,stdin=words)
    lines = gnu.splitlines()
    assert len(lines) == len(probes)
    (out/f'{label}.gnu.txt').write_text(''.join(f'{addr:#x}\t{s}\n' for addr,s in zip(probes,lines)))
    (out/f'{label}.gnu-stderr.txt').write_text(diagnostics)
    gnu_checked = 0
    for addr,got,ref in zip(probes,results,lines):
        hits = [(lo,hi,row) for lo,hi,row in spans if lo<=addr<hi]
        assert int(got['address'],16) == addr
        if not hits:
            assert got['status'] == 'unmapped' and not got['matches'], (label,addr,got)
        else:
            assert len(hits) == 1 and got['status'] == 'mapped' and len(got['matches']) == 1
            lo,hi,row = hits[0]
            hit = got['matches'][0]
            assert (int(hit['start'],16),int(hit['end'],16),hit['line'],hit['column']) == (
                lo,hi,row['line'],row['column'])
            if not edge:
                filename, gline = ref.rsplit(':',1)
                assert (posixpath.normpath(filename),int(gline.split()[0])) == (
                    hit['file'],hit['line']), (label,hex(addr),ref,hit)
                gnu_checked += 1
        if edge:
            hand = (11 if 0x401000<=addr<0x401002 else 14 if 0x401002<=addr<0x401004
                    else 20 if 0x401008<=addr<0x40100b else None)
            assert (got['matches'][0]['line'] if got['matches'] else None) == hand
    return dict(file=label,units=len(set(r['unit'] for r in rows)), rows=len(rows),
                intervals=len(spans), addresses=len(probes), unique_gnu_checks=gnu_checked,
                unmapped=sum(r['status']=='unmapped' for r in results))


def check_errors(out, work):
    run('gcc','-gdwarf-4','-O0','-no-pie','samples/main.c','samples/score.c',
        '-o',str(work/'v4'))
    run('objcopy','--compress-debug-sections=zlib','gcc','compressed',cwd=work)
    (work/'short').write_bytes((work/'gcc').read_bytes()[:96])
    checks = [('v4','0','unit 0x0: expected DWARF version 5'),
              ('compressed','0','compressed section'),
              ('short','0','invalid ELF section table'),
              ('edge.o','0','expected a linked'),
              ('gcc','nope','invalid hexadecimal address'),
              ('gcc','10000000000000000','exceeds 64 bits')]
    log = []
    for binary, address, reason in checks:
        p = subprocess.run([sys.executable,'-B',CLI,'query',binary,address], cwd=work,
                           text=True,capture_output=True)
        assert p.returncode == 2 and reason in p.stderr and not p.stdout, (binary,p.stderr)
        log.append(f'{binary} {address} | exit={p.returncode} | {p.stderr.strip()}')
    (out/'cli-errors.txt').write_text('\n'.join(log)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    out = parser.parse_args().output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    versions = [run(tool,'--version')[0].splitlines()[0] for tool in (
        'gcc','clang','llvm-dwarfdump','addr2line','as','ld')]
    (out/'versions.txt').write_text('\n'.join(versions)+'\n')
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        stats = []
        for compiler in ('gcc','clang'):
            run(compiler,'-gdwarf-5','-O0',f'-fdebug-prefix-map={ROOT}=.','-fno-pie',
                '-no-pie','samples/main.c','samples/score.c','-o',str(work/compiler))
            run(str(work/compiler))
            stats.append(check(out,work,compiler))
        run('as','samples/boundaries.s','-o',str(work/'edge.o'))
        run('ld','-Ttext=0x401000','edge.o','-o','edge',cwd=work)
        stats.append(check(out,work,'edge',edge=True))
        check_errors(out,work)
    report = json.dumps(stats,indent=2)+'\n'
    (out/'summary.json').write_text(report)
    print(report,end='')


if __name__ == '__main__':
    main()

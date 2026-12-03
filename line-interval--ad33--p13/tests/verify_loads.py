"""Cross-check release-style ELF line queries against independent GNU/LLVM output."""
import argparse
from collections import Counter
from itertools import groupby
import json
from pathlib import Path
import re
import sys
import tempfile

from verify import CLI, ROOT, read_llvm, run


def readable_loads(text):
    """Extract LOAD rows from GNU readelf -lW, retaining the program header index."""
    pattern = re.compile(r'^\s*(\S+)\s+(0x\w+)\s+(0x\w+)\s+(0x\w+)\s+'
                         r'(0x\w+)\s+(0x\w+)\s+([ RWE]*)\s+(0x\w+)\s*$', re.M)
    headers = []
    for index, row in enumerate(pattern.finditer(text)):
        kind, offset, addr, _, file_size, mem_size, flags, _ = row.groups()
        if kind != 'LOAD':
            continue
        start = int(addr, 16)
        bits = sum(bit for name, bit in [('R', 4), ('W', 2), ('E', 1)] if name in flags)
        headers.append(dict(header=index, flags=hex(bits), offset=hex(int(offset, 16)),
                            start=hex(start), file_end=hex(start+int(file_size, 16)),
                            memory_end=hex(start+int(mem_size, 16))))
    return headers


def endpoints(obj):
    return int(obj['start'],16), int(obj['end'],16)


def source_key(row):
    unit = row['unit']
    return (int(unit,16) if isinstance(unit,str) else unit,
            row['sequence'], row['line'], row['column'])


def consecutive(values):
    # Use a byte-by-byte oracle on these small binaries, independent of range clipping code.
    groups = groupby(enumerate(values), key=lambda pair: pair[1]-pair[0])
    for _, entries in groups:
        group = [address for _,address in entries]
        yield group[0], group[-1]+1


def cli(action, binary, work, stdin=None):
    output, _ = run(sys.executable, '-B', CLI, action, binary, cwd=work, stdin=stdin)
    return [json.loads(line) for line in output.splitlines()]


def verify(out, work, binary, compiler=False, gc=False):
    phdrs, _ = run('readelf','-lW',binary,cwd=work)
    raw, _ = run('llvm-dwarfdump','--debug-line',binary,cwd=work)
    symbols, _ = run('nm','-n','--defined-only',binary,cwd=work)
    (out/f'{binary}.tools.txt').write_text(phdrs+'\n'+symbols+'\n'+raw)
    all_headers = readable_loads(phdrs)
    headers = [h for h in all_headers if int(h['flags'],16) & 1]
    raw_rows = read_llvm(raw)
    rows = cli('rows',binary,work)
    assert raw_rows and [{k: row[k] for k in want} for row, want in zip(rows, raw_rows)] == raw_rows
    assert len(rows) == len(raw_rows)

    audit = cli('audit',binary,work)
    (out/f'{binary}.audit.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in audit))
    assert audit[0]['loads'] == headers and headers, (binary, audit, headers)
    assert audit[0]['non_executable_loads'] == [h for h in all_headers if h not in headers]
    exec_bytes = set()
    for h in headers:
        exec_bytes.update(range(int(h['start'],16),int(h['file_end'],16)))
    probes = set(range(15))
    covered = []
    exceptional = []
    for a,b in zip(raw_rows,raw_rows[1:]):
        lo,hi = a['address'],b['address']
        if a['end_sequence'] or lo == hi:
            continue
        probes.update(range(max(0,lo-1),hi+1))
        keep = list(consecutive(i for i in range(lo,hi) if i in exec_bytes))
        drop = list(consecutive(i for i in range(lo,hi) if i not in exec_bytes))
        covered.extend((x,y,source_key(a)) for x,y in keep)
        if drop:
            exceptional.append(((lo,hi),source_key(a),keep,drop))
    actual_spans = [s for s in audit if s['record']=='line_span']
    assert len(actual_spans) == len(exceptional)
    for rec,(span,src,keep,drop) in zip(actual_spans,exceptional):
        assert (endpoints(rec['raw']), source_key(rec['source'])) == (span,src)
        assert [endpoints(p) for p in rec['retained']] == keep
        excluded = []
        for part in rec['excluded']:
            lo,hi = endpoints(part)
            for addr in range(lo,hi):
                overlapping = [h for h in all_headers
                               if int(h['start'],16) <= addr < int(h['memory_end'],16)]
                zero_fills = [h for h in overlapping if h in headers and addr>=int(h['file_end'],16)]
                reason = ('executable_zero_fill' if zero_fills else
                          'non_executable_load' if overlapping else 'outside_loads')
                assert part['reason'] == reason
                assert part['headers'] == [h['header'] for h in (zero_fills or overlapping)]
                excluded.append(addr)
        assert list(consecutive(excluded)) == drop
        assert rec['action'] == ('clipped' if keep else 'excluded')
    overlaps = [s for s in audit if s['record']=='overlap']
    segments = [p for s in actual_spans for p in s['retained']] + overlaps
    for part in segments:
        lo,hi = endpoints(part)
        assert part['headers'] == [h['header'] for h in headers
                if max(lo,int(h['start'],16)) < min(hi,int(h['file_end'],16))]

    probes = sorted(probes)
    words = '\n'.join(map(hex,probes))+'\n'
    queries = cli('query',binary,work,stdin=words)
    gnu,stderr = run('addr2line','-e',binary,cwd=work,stdin=words)
    (out/f'{binary}.queries.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in queries))
    gnu_lines = gnu.splitlines()
    assert len(probes) == len(queries) == len(gnu_lines)
    gnu_log = ''.join(f'{a:#x}\t{line}\n' for a,line in zip(probes,gnu_lines))
    (out/f'{binary}.gnu.txt').write_text(gnu_log+'\nSTDERR\n'+stderr)
    for addr, got, reference in zip(probes,queries,gnu_lines):
        want = sorted((lo,hi,src) for lo,hi,src in covered if lo<=addr<hi)
        actual = sorted((*endpoints(s),source_key(s)) for s in got['matches'])
        assert actual == want and int(got['address'],16)==addr, (binary,addr,actual,want)
        assert got['status']==('unmapped','mapped','ambiguous')[min(len(want),2)]
        overlap = [s for s in overlaps if endpoints(s)[0]<=addr<endpoints(s)[1]]
        if len(want)>1:
            assert len(overlap)==1 and sorted(map(source_key,overlap[0]['sources']))==sorted(x[2] for x in want)
        else:
            assert not overlap
        if compiler and want:
            filename,line = reference.rsplit(':',1)
            assert len(want)==1 and Path(filename)==Path(got['matches'][0]['file'])
            assert int(line.split()[0])==want[0][2][2]
        if compiler and not want:
            assert reference.rsplit(':',1)[-1] in ('0','?'), (binary,addr,reference)
        if compiler and addr<15:
            assert reference in ('??:0','??:?') and not want

    by_address = {int(r['address'],16):r for r in queries}
    if compiler:
        symbols_by_name = {w[2]:int(w[0],16) for s in symbols.splitlines() if len(w:=s.split())==3}
        assert ('dropped' in symbols_by_name) != gc
        for symbol in ('used','main') if gc else ('used','main','dropped'):
            assert by_address[symbols_by_name[symbol]]['status']=='mapped'
        if gc:
            assert actual_spans and all(r['action']=='excluded' for r in actual_spans)
            assert set(i for r in actual_spans for i in range(*endpoints(r['raw']))) == set(range(14))
        else:
            assert not actual_spans
    elif binary=='zero':
        assert by_address[0]['matches'][0]['line']==11
        assert by_address[4]['status']==by_address[11]['status']=='unmapped'
    else:
        assert [endpoints(p) for p in overlaps] == [(0x4002,0x4004),(0x4008,0x400a)]
        assert len(actual_spans)==2 and all(s['action']=='clipped' for s in actual_spans)
    return dict(binary=binary,raw_rows=len(rows),probes=len(probes),gnu_checked=len(probes) if compiler else 0,
                exclusions=sum(s['action']=='excluded' for s in actual_spans),
                clipped=sum(s['action']=='clipped' for s in actual_spans),overlaps=len(overlaps),
                statuses=dict(Counter(q['status'] for q in queries)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    out = p.parse_args().output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        for compiler in ('gcc','clang'):
            for gc in (False,True):
                label = compiler+('-gc' if gc else '-keep')
                gc_flag = '-Wl,--gc-sections' if gc else '-Wl,--no-gc-sections'
                run(compiler,'-gdwarf-5','-O0','-ffunction-sections',f'-fdebug-prefix-map={ROOT}=.',
                    gc_flag,'-no-pie','samples/link-gc.c','-o',str(work/label))
                run(str(work/label))
                results.append(verify(out,work,label,compiler=True,gc=gc))
        run('as','samples/boundaries.s','-o',str(work/'zero.o'))
        run('ld','-Ttext=0','zero.o','-o','zero',cwd=work)
        results.append(verify(out,work,'zero'))
        run('as','samples/overlap.s','-o',str(work/'overlap.o'))
        run('ld','-T',str(ROOT/'samples/overlap.ld'),'overlap.o','-o','overlap',cwd=work)
        results.append(verify(out,work,'overlap'))
    report = json.dumps(results,indent=2)+'\n'
    (out/'summary.json').write_text(report)
    print(report,end='')


if __name__ == '__main__':
    main()

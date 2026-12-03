"""Inspect original tool rows and cross-check independently calculated spans."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=out) as tmp:
    work = Path(tmp)
    exe = work / 'boundaries.elf'
    subprocess.run(['as', str(root / 'samples/boundaries.s'), '-o', str(work/'fixture.o')], check=True)
    subprocess.run(['ld', '-Ttext=0x401000', str(work/'fixture.o'), '-o', str(exe)], check=True)
    dump = subprocess.check_output(['llvm-dwarfdump', '--debug-line', exe.name], cwd=work, text=True)
(out/'llvm.txt').write_text(dump)
rows = [(int(a,16)-0x401000,int(l),int(c),'end_sequence' in flags)
        for a,l,c,flags in re.findall(r'^(0x\w+)\s+(\d+)\s+(\d+)([^\n]*)', dump, re.M)]
assert rows == [(0,10,2,False),(0,11,4,False),(2,14,4,False),
                (4,14,4,True),(8,20,0,False),(11,20,0,True)], rows
spans = [(a,rows[i+1][0],line) for i,(a,line,_,end) in enumerate(rows)
         if not end and rows[i+1][0]>a]
assert spans == [(0,2,11),(2,4,14),(8,11,20)]
for address in range(12):
    line = next((n for lo,hi,n in spans if lo<=address<hi), None)
    print(hex(0x401000+address), line if line is not None else 'unmapped')

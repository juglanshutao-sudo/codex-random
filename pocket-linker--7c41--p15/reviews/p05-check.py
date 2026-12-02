"""GNU binutils comparison for a small x86-64 little-endian relocation example."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

linker = Path(__file__).resolve().parents[1]/'linker.py'
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    def command(*args):
        return subprocess.run(args,cwd=root,check=True,capture_output=True)
    # GLIBC is not needed. GAS emits a weak public subroutine address reference
    # and a PC-relative 32-bit reference. The second object overrides the weak one.
    (root/'a.s').write_text('.section .record,"a"\n.weak point\npoint:\n.reloc ., R_X86_64_32, point+3\n.long 0\n.reloc ., R_X86_64_PC32, point\n.long 0\n')
    (root/'b.s').write_text('.section .record,"a"\n.global point\npoint:\n.byte 0xa5\n')
    (root/'layout.ld').write_text('SECTIONS { . = 0x100; .record : { *(.record) } }\n')
    rows = []
    for obj, size, bind in [('a',8,'weak'),('b',1,'strong')]:
        spec=dict(object=obj,sections=[dict(name='.record',hex='00'*size if obj=='a' else 'a5')],
                  symbols=[dict(name='point',section='.record',offset=0,binding=bind)])
        if obj=='a':
            spec['relocations']=[dict(section='.record',offset=0,type='ABS32',symbol='point',addend=3),
                                 dict(section='.record',offset=4,type='PC32',symbol='point')]
        (root/(obj+'.json')).write_text(json.dumps(spec))
        command('as','-o',obj+'.o',obj+'.s')
    command('ld','-T','layout.ld','-o','native.elf','a.o','b.o')
    command('objcopy','-O','binary','-j','.record','native.elf','native.bin')
    command(sys.executable,str(linker),'a.json','b.json','--base','0x100','-o','result.zip')
    with ZipFile(root/'result.zip') as archive:
        image=archive.read('image.bin')
        assert image==(root/'native.bin').read_bytes()==bytes.fromhex('0b01000004000000a5')
        print('GNU ld and Pocket Linker agree:', image.hex(' '))
        rows=json.loads(archive.read('map.json'))['patches']
        print([(r['type'],r['S'],r['A'],r['P'],r['value']) for r in rows])

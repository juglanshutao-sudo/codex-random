import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.dwarfline import LoadSegment, ExecutionMap, FormatError, Index, decode, execution_map, paths, section_bytes

PREFIX = bytes((1, 1, 1, 251, 14, 13, 0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0, 1))
TABLES = b'\x01\x01\x08\x01.\0' + b'\x01\x01\x08\x01t.c\0'
SET_FILE = b'\x04\x00'
END = b'\0\x01\x01'


def u32(n):
    return n.to_bytes(4, 'little')


def unit(program, header=None, version=5):
    h = PREFIX + TABLES if header is None else header
    data = struct.pack('<HBBI', version, 8, 0, len(h)) + h + program
    return u32(len(data)) + data


def read(data, **sections):
    return decode({'.debug_line': data, **sections})


class DecoderTests(unittest.TestCase):
    def test_transient_flags_and_extensions(self):
        program = (SET_FILE + b'\x06\x07\x0a\x0b\x0c\x03\0\x02\x04\x07' +
                   b'\0\x03\x91xx' + b'\x01\x08\x09\x05\x00\x03\x7f\x01' + END)
        a,b,c = read(unit(program))
        self.assertEqual((a.state.is_stmt,a.state.basic_block,a.state.prologue_end,
                          a.state.epilogue_begin,a.state.discriminator,a.state.isa),
                         (False,True,True,True,7,3))
        self.assertEqual((b.state.address,b.state.line,b.state.basic_block,b.state.prologue_end,
                          b.state.epilogue_begin,b.state.discriminator), (22,0,False,False,False,0))
        self.assertTrue(c.end_sequence)

    def test_unknown_standard_opcode_consumes_declared_operands(self):
        header = PREFIX[:5]+bytes([14])+PREFIX[6:]+bytes([2])+TABLES
        rows = read(unit(SET_FILE+b'\x0d\x81\x01\x04\x01'+END, header))
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0].state.address,0)

    def test_overlap_between_units_returns_both(self):
        one = unit(SET_FILE + b'\x01\x02\x03'+END)
        idx = Index(read(one + one), ExecutionMap([LoadSegment(0, 5, 0, 0, 3, 3)]))
        self.assertEqual([r['unit'] for r in idx.find(2)], ['0x0',hex(len(one))])
        self.assertEqual(idx.find(3),[])

    def test_strp_and_relative_dirs(self):
        dirs = b'\x01\x01\x0e\x02'+u32(0)+u32(7)
        files = b'\x02\x01\x1f\x02\x0f\x01'+u32(0)+b'\x01'
        data = unit(SET_FILE+b'\x01'+END, PREFIX+dirs+files)
        rows = read(data, **{'.debug_str':b'/build\0lib\0','.debug_line_str':b'f.c\0'})
        self.assertEqual(rows[0].path,'/build/lib/f.c')
        with self.assertRaisesRegex(FormatError,'unit 0x0: invalid .debug_str'):
            read(data)
        self.assertEqual(paths([], [{1:'/a/f.c'}]), ['/a/f.c'])
        with self.assertRaisesRegex(FormatError, 'invalid directory index'):
            paths([{1:'.'}], [{1:'f.c',2:3}])

    def test_bad_units_context(self):
        valid = unit(SET_FILE + b'\x01' + END)
        errors = [
            (unit(b'',version=4), 'version 5'), (b'\xff'*4, 'DWARF64'),
            (valid[:-1], 'truncated'), (unit(SET_FILE+b'\x01'), 'unterminated'),
            (unit(SET_FILE+b'\x02'+b'\xff'*10),'LEB128'),
            (unit(b'\x01'+END), 'invalid file index'),
            (unit(SET_FILE+b'\x02\x08\x01\x00\x09\x02'+bytes(8)+END),'decreasing'),
            (unit(b'',PREFIX+b'\x01\x01\x7e\x01?'),'unsupported DW_FORM'),
            (unit(b'\x00\x01\x03'), 'define_file'),
            (unit(SET_FILE+b'\x00\x02\x01\x00'), 'invalid length'),
        ]
        for bad, message in errors:
            with self.subTest(message=message):
                with self.assertRaisesRegex(FormatError, f'unit {len(valid):#x}: .*{message}'):
                    read(valid+bad)

    def test_load_union_and_zero_fill(self):
        loads = [LoadSegment(0,5,0,3,11,11), LoadSegment(2,5,8,7,15,19),
                 LoadSegment(3,5,16,15,16,16), LoadSegment(5,5,17,21,21,22)]
        covered = ExecutionMap(loads)
        self.assertEqual(list(covered.intersections(0,64)),[(3,16)])
        self.assertEqual(list(covered.intersections(16,22)),[])
        self.assertEqual(list(covered.intersections(8,10)),[(8,10)])
        self.assertEqual(list(ExecutionMap([]).intersections(0,64)),[])

    def test_invalid_program_header_bounds(self):
        blob = bytearray(120)
        struct.pack_into('<Q',blob,32,64)
        struct.pack_into('<HH',blob,54,56,2)
        with self.assertRaisesRegex(FormatError,'program header table'):
            execution_map(blob)
        struct.pack_into('<HH',blob,54,56,1)
        # PF_X LOAD with p_filesz > p_memsz.
        struct.pack_into('<IIQQQQQQ',blob,64,1,5,0,0,0,9,8,1)
        with self.assertRaisesRegex(FormatError,'PT_LOAD #0 bounds'):
            execution_map(blob)
        # Read-only LOAD has no executable bytes.
        struct.pack_into('<IIQQQQQQ',blob,64,1,4,0,0,0,8,8,1)
        self.assertEqual(execution_map(blob).ranges,[])

    def test_wrong_elf(self):
        with self.assertRaisesRegex(FormatError, 'ELF64'):
            section_bytes(b'wrong')
        header = bytearray(64)
        header[:7] = b'\x7fELF\x02\x01\x01'
        struct.pack_into('<HHI',header,16,1,62,1)
        with self.assertRaisesRegex(FormatError,'linked'):
            section_bytes(bytes(header))


if __name__ == '__main__':
    unittest.main()

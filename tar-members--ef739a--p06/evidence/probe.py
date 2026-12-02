"""Generate an independent newc fixture with the system libarchive writer."""
from ctypes import CDLL, c_char_p, c_int, c_int64, c_size_t, c_ssize_t, c_uint, c_void_p
from ctypes.util import find_library
from pathlib import Path
import sys

lib = CDLL(find_library('archive') or 'libarchive.so')


def api(name, result, *args):
    fn = getattr(lib, 'archive_' + name)
    fn.restype = result
    fn.argtypes = args
    return fn


writer = api('write_new', c_void_p)()
set_format = api('write_set_format_cpio_newc', c_int, c_void_p)
open_path = api('write_open_filename', c_int, c_void_p, c_char_p)
header = api('write_header', c_int, c_void_p, c_void_p)
write_data = api('write_data', c_ssize_t, c_void_p, c_char_p, c_size_t)
new = api('entry_new', c_void_p)
free = api('entry_free', None, c_void_p)
assert set_format(writer) == 0
assert open_path(writer, bytes(Path(sys.argv[1]))) == 0
for path, data in [(b'bin/rescue-shell', b''), (b'bin/sh', b'initramfs check\n')]:
    entry = new()
    for key, kind, value in [('pathname', c_char_p, path), ('mode', c_uint, 0o100755),
                              ('ino64', c_int64, 53), ('nlink', c_uint, 2), ('size', c_int64, len(data))]:
        api('entry_set_' + key, None, c_void_p, kind)(entry, value)
    assert header(writer, entry) == 0
    assert write_data(writer, data, len(data)) == len(data)
    free(entry)
assert api('write_close', c_int, c_void_p)(writer) == 0
assert api('write_free', c_int, c_void_p)(writer) == 0
raw = Path(sys.argv[1]).read_bytes()
print('libarchive', api('version_string', c_char_p)().decode())
pos = 0
while raw[pos:pos + 6] == b'070701':
    ino, _, _, _, links, _, size, *rest = [int(raw[pos+i:pos+i+8], 16) for i in range(6, 110, 8)]
    name_size = rest[-2]
    name = raw[pos+110:pos+110+name_size-1].decode()
    print(pos, name, 'inode', ino, 'nlink', links, 'stored', size)
    pos = (pos + 110 + name_size + 3) & ~3
    pos = (pos + size + 3) & ~3

"""ctypes ABI binding to libogg 1.x for independent fixture verification."""
import ctypes as C
from ctypes.util import find_library

LONG = C.c_long
PTR = C.c_void_p
INT = C.c_int
I64 = C.c_int64


class Sync(C.Structure):
    _fields_ = [('data', PTR)] + [(name, INT) for name in
                                  ('storage', 'fill', 'returned', 'unsynced', 'headerbytes', 'bodybytes')]


class Stream(C.Structure):
    _fields_ = ([('body_data', PTR)] +
                [(n, LONG) for n in ('body_storage', 'body_fill', 'body_returned')] +
                [('lacing_vals', PTR), ('granule_vals', PTR)] +
                [(n, LONG) for n in ('lacing_storage', 'lacing_fill', 'lacing_packet', 'lacing_returned')] +
                [('header', C.c_ubyte * 282), ('header_fill', INT), ('eos', INT), ('bos', INT),
                 ('serial', LONG), ('page', LONG), ('packetno', I64), ('granule', I64)])


class Page(C.Structure):
    _fields_ = [('header', PTR), ('header_len', LONG), ('body', PTR), ('body_len', LONG)]


class Packet(C.Structure):
    _fields_ = [('data', PTR), ('size', LONG), ('bos', LONG), ('eos', LONG),
                ('granule', I64), ('number', I64)]


def read(data):
    library = find_library('ogg')
    if not library:
        raise RuntimeError('对照测试需要 libogg 1.x 共享库')
    ogg = C.CDLL(library)
    for name, arguments, returns in [
        ('sync_init', [Sync], INT), ('sync_clear', [Sync], INT),
        ('sync_buffer', [Sync, LONG], PTR), ('sync_wrote', [Sync, LONG], INT),
        ('sync_pageout', [Sync, Page], INT), ('page_serialno', [Page], INT),
        ('stream_init', [Stream, INT], INT), ('stream_clear', [Stream], INT),
        ('stream_pagein', [Stream, Page], INT), ('stream_packetout', [Stream, Packet], INT)
    ]:
        func = getattr(ogg, 'ogg_' + name)
        func.argtypes = [C.POINTER(arg) if issubclass(arg, C.Structure) else arg for arg in arguments]
        func.restype = returns
    sync, page, packet = Sync(), Page(), Packet()
    streams = {}
    assert ogg.ogg_sync_init(C.byref(sync)) == 0
    result = []
    try:
        buf = ogg.ogg_sync_buffer(C.byref(sync), len(data))
        assert buf
        C.memmove(buf, data, len(data))
        assert ogg.ogg_sync_wrote(C.byref(sync), len(data)) == 0
        while (status := ogg.ogg_sync_pageout(C.byref(sync), C.byref(page))) != 0:
            assert status == 1, 'libogg sync failure'
            serial = ogg.ogg_page_serialno(C.byref(page))
            if serial not in streams:
                streams[serial] = Stream()
                assert ogg.ogg_stream_init(C.byref(streams[serial]), serial) == 0
            stream = C.byref(streams[serial])
            assert ogg.ogg_stream_pagein(stream, C.byref(page)) == 0
            while (status := ogg.ogg_stream_packetout(stream, C.byref(packet))) != 0:
                assert status == 1, 'libogg reports packet hole'
                result.append((serial & 0xffffffff, C.string_at(packet.data, packet.size),
                               packet.granule))
    finally:
        for stream in streams.values():
            ogg.ogg_stream_clear(C.byref(stream))
        ogg.ogg_sync_clear(C.byref(sync))
    return result

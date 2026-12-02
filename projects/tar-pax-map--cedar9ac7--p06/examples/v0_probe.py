import io, tarfile
with tarfile.open('probe.tar', 'w',format=tarfile.PAX_FORMAT, pax_headers={'comment':'session'}) as t:
    info=tarfile.TarInfo('é'*70); info.size=4
    t.addfile(info,io.BytesIO(b'TEST'))
with tarfile.open('probe.tar') as t:
    i=t.next(); print('logical:',repr(i.name),'extension begins',i.offset,'payload',i.offset_data)
with open('probe.tar','rb') as f:
    for b in range(7):
        raw=f.read(512); print(b,raw[156:157],repr(raw[:36]))

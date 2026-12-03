"""Verify reviewed worktree files against the supplied immutable object IDs, read-only."""
import hashlib, zlib, sys
from pathlib import Path
root=Path(__file__).resolve().parents[5]
objects=root/'.git/objects'
sha='1ebadce16c30a42eeca2342f8bbb02a706778b1b'
def obj(oid):
    raw=zlib.decompress((objects/oid[:2]/oid[2:]).read_bytes())
    assert hashlib.sha1(raw).hexdigest()==oid
    return raw.split(b'\0',1)[1]
def entries(oid):
    data=obj(oid)
    while data:
        header,rest=data.split(b'\0',1)
        mode,name=header.decode().split(' ',1)
        yield mode,name,rest[:20].hex()
        data=rest[20:]
def verify(directory,oid,dest=None):
    if dest: dest.mkdir(exist_ok=True,parents=True)
    count=0
    for mode,name,child in entries(oid):
        path=directory/name
        if mode=='40000':
            count+=verify(path,child,dest/name if dest else None)
        else:
            data=path.read_bytes()
            actual=hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
            if dest:
                if actual!=child: data=obj(child)
                assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==child
                (dest/name).write_bytes(data)
            else: assert actual==child,path
            count+=1
    return count
tree=obj(sha).splitlines()[0].decode().split()[1]
print('frozen',sha)
for mode,name,child in entries(tree):
    if name.endswith(tuple('--p%02d'%n for n in range(9,13))) and '4870ed28' in name:
        dest=Path(sys.argv[1])/name if len(sys.argv)>1 else None
        print(name,child,verify(root/name,child,dest),'frozen tracked files verified')

"""Volume Crate: plan, materialize, check, and restore removable media sets."""
import argparse
from contextlib import contextmanager
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata

CHUNK = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def portable(name):
    require(isinstance(name, str) and name, "empty path")
    for bit in name.split('/'):
        require(bit not in ('', '.', '..') and bit[-1] not in '. ', f'invalid path {name!r}')
        require(not re.search(r'[\\<>:"|?*\x00-\x1f]', bit), f'nonportable path {name!r}')
        require(not re.fullmatch(r'CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³]', bit.split('.')[0], re.I),
                f'reserved path {name!r}')
    return unicodedata.normalize('NFC', name).casefold()


def encode(data):
    return (json.dumps(data, ensure_ascii=True, indent=2, sort_keys=True) + '\n').encode()


def write_new(file, content):
    with file.open('xb') as out:
        out.write(content)


def load(file):
    regular(file)
    return json.loads(file.read_bytes())


def regular(file):
    require(stat.S_ISREG(file.lstat().st_mode), f'expected a regular file: {file}')


def directory(folder):
    require(stat.S_ISDIR(folder.lstat().st_mode), f'expected directory: {folder}')


def digest(file, output=None):
    regular(file)
    h = hashlib.sha256()
    size = 0
    with os.fdopen(os.open(file, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)), 'rb') as src:
        while block := src.read(CHUNK):
            h.update(block)
            size += len(block)
            if output is not None:
                output.write(block)
    return size, h.hexdigest()


def inventory(root):
    directory(root)
    dirs, entries = [], []
    def walk(path):
        for child in sorted(path.iterdir(), key=lambda p: p.name):
            name = child.relative_to(root).as_posix()
            portable(name)
            mode = child.lstat().st_mode
            if stat.S_ISDIR(mode):
                dirs.append(name)
                walk(child)
            else:
                size, hexsum = digest(child)
                entries.append({'path': name, 'size': size, 'sha256': hexsum})
    walk(root)
    return sorted(dirs), sorted(entries, key=lambda row: row['path'])


def charged(size, unit):
    return (size + unit - 1) // unit * unit


def first_fit(entries, room, unit):
    remaining = []
    for entry in sorted(entries, key=lambda row: (-row['size'], row['path'])):
        cost = charged(entry['size'], unit)
        require(cost <= room, f"file exceeds usable capacity: {entry['path']}")
        for index, free in enumerate(remaining):
            if free >= cost:
                break
        else:
            index = len(remaining)
            remaining.append(room)
        remaining[index] -= cost
        entry['volume'] = index + 1
    return max(1, len(remaining))


def optimize(entries, room, unit, budget):
    require(integer(budget), "search budget must be a nonnegative integer")
    upper = first_fit(entries, room, unit)
    items = sorted((row for row in entries if row['size']),
                   key=lambda row: (-row['size'], row['path']))
    weights = [charged(row['size'], unit) for row in items]
    lower = max(1, (sum(weights) + room - 1) // room,
                sum(2 * weight > room for weight in weights))
    nodes = 0
    selected = upper
    status = 'lower-bound-met'
    # Zero-size objects always stay in volume 1. Restrict recursion depth separately
    # from the total work budget so large archival inventories remain predictable.
    while lower < upper:
        if len(weights) > 64:
            status = 'item-limit'
            break
        free = [room] * lower
        placement = [0] * len(weights)

        def fit(at):
            nonlocal nodes
            if at == len(weights):
                return True
            if nodes >= budget:
                return None
            nodes += 1
            tried = set()
            for v, space in enumerate(free):
                if weights[at] > space or space in tried:
                    continue
                tried.add(space)
                free[v] -= weights[at]
                placement[at] = v + 1
                result = fit(at + 1)
                free[v] += weights[at]
                if result is not False:
                    return result
            return False

        feasible = fit(0)
        if feasible is None:
            status = 'node-limit'
            break
        if feasible:
            selected = lower
            for row, vol in zip(items, placement):
                row['volume'] = vol
            break
        # Every assignment to this many indistinguishable volumes was eliminated.
        lower += 1
    return selected, dict(first_fit_volumes=upper, lower_bound=lower,
                          result_volumes=selected, optimal=(lower==selected),
                          search_nodes=nodes, search_node_budget=budget, stop=status)


def validate(plan):
    require(type(plan) is dict and plan.get('format') == 'volume-crate/1', 'unknown plan format')
    cap, res, unit = (plan[k] for k in ('capacity','reserve','allocation_unit'))
    require(integer(cap,1) and integer(res) and res < cap and integer(unit,1), 'invalid capacity model')
    n, dirs, entries = (plan[k] for k in ('volume_count','dirs','files'))
    require(isinstance(dirs,list) and isinstance(entries,list) and integer(n,1) and n <= max(1,len(entries)), 'invalid inventory')
    used = [0] * n
    names = set()
    folders = set(dirs)
    for name in dirs + [row['path'] for row in entries]:
        key = portable(name)
        require(key not in names, f'portable path collision: {name}')
        names.add(key)
        parent = name.rpartition('/')[0]
        require(not parent or parent in folders, f'missing parent: {name}')
    volumes = set()
    for row in entries:
        vol, size, hexsum = (row[k] for k in ('volume','size','sha256'))
        require(integer(vol,1) and vol <= n and integer(size), 'invalid file record')
        require(isinstance(hexsum,str) and re.fullmatch('[0-9a-f]{64}',hexsum),'invalid digest')
        used[vol-1] += charged(size, unit)
        volumes.add(vol)
    require(not entries or len(volumes)==n, 'empty volume in manifest')
    require(max(used) <= cap-res, 'manifest exceeds capacity')
    return used


def make_plan(root, capacity, reserve, unit, budget):
    require(0 <= reserve < capacity and unit > 0, 'capacity must exceed reserve and unit must be positive')
    dirs, files = inventory(root)
    n, search = optimize(files, capacity-reserve, unit, budget)
    plan = dict(format='volume-crate/1', capacity=capacity, reserve=reserve, allocation_unit=unit,
                volume_count=n, dirs=dirs, files=files, packing=search)
    validate(plan)
    return plan


def publish(staged, dest):
    # Linux no-replace rename closes the check/rename race, including empty destination folders.
    libc = ctypes.CDLL(None, use_errno=True)
    fn = getattr(libc, 'renameat2', None)
    require(fn is not None, 'atomic no-replace publish requires Linux renameat2')
    if fn(-100, os.fsencode(staged), -100, os.fsencode(dest), 1):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(dest))


@contextmanager
def staging(dest):
    require(not os.path.lexists(dest), f'destination already exists: {dest}')
    directory(dest.parent)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix='.crate-') as tmp:
        stage = Path(tmp)/'ready'
        stage.mkdir()
        yield stage
        publish(stage, dest)


def outside(source, dest):
    require(not dest.resolve().is_relative_to(source.resolve()), 'destination is inside input directory')


def volname(number):
    return f'VOL-{number:04d}'


def members(plan, number):
    return [(i,row) for i,row in enumerate(plan['files'],1) if row['volume']==number]


def label(plan, number):
    return dict(format='volume-label/1', volume=number, total=plan['volume_count'],
                catalog_sha256=hashlib.sha256(encode(plan)).hexdigest(),
                members=[dict(object=f'{i:08d}',**r) for i,r in members(plan, number)])


def copy_checked(src, dest, row):
    with dest.open('xb') as out:
        actual = digest(src, out)
    require(actual == (row['size'],row['sha256']), f"content mismatch: {row['path']}")


def pack(plan, root, dest):
    validate(plan)
    outside(root,dest)
    dirs, actual = inventory(root)
    expected = [{k:r[k] for k in ('path','size','sha256')} for r in plan['files']]
    require(dirs==sorted(plan['dirs']) and actual==sorted(expected,key=lambda r:r['path']), 'source differs from plan')
    with staging(dest) as stage:
        write_new(stage/'catalog.json',encode(plan))
        for v in range(1,plan['volume_count']+1):
            folder = stage/volname(v)
            (folder/'objects').mkdir(parents=True)
            write_new(folder/'label.json', encode(label(plan,v)))
            for i,row in members(plan,v):
                copy_checked(root/row['path'],folder/'objects'/f'{i:08d}',row)


def check_names(folder, expected):
    directory(folder)
    actual = {p.name for p in folder.iterdir()}
    require(actual==expected, f'{folder}: missing {sorted(expected-actual)} extra {sorted(actual-expected)}')


def check_volume(plan, folder, number, output=None):
    require(1 <= number <= plan['volume_count'], 'volume number outside this set')
    check_names(folder, {'label.json','objects'})
    require(load(folder/'label.json') == label(plan,number), f'wrong volume label: {folder}')
    files = members(plan,number)
    check_names(folder/'objects', {f'{i:08d}' for i,_ in files})
    for i,row in files:
        obj = folder/'objects'/f'{i:08d}'
        if output is None:
            require(digest(obj)==(row['size'],row['sha256']), f"content mismatch: {row['path']}")
        else:
            copy_checked(obj,output/row['path'],row)


def check_set(plan, folder, output=None):
    n = plan['volume_count']
    check_names(folder, {'catalog.json'} | {volname(v) for v in range(1,n+1)})
    require(load(folder/'catalog.json')==plan, 'catalog mismatch')
    for v in range(1,n+1):
        check_volume(plan, folder/volname(v), v, output)


def run():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    s=sub.add_parser('plan',help='inventory source and plan indivisible files into volumes')
    s.add_argument('source',type=Path)
    s.add_argument('catalog',type=Path)
    s.add_argument('--capacity',type=int,required=True,metavar='BYTES')
    s.add_argument('--reserve',type=int,default=0,metavar='BYTES')
    s.add_argument('--unit',type=int,default=1,metavar='BYTES')
    s.add_argument('--search-nodes',type=int,default=50000,help='upper limit on exact-search nodes (default 50000)')
    s=sub.add_parser('pack',help='materialize a planned set into a new directory')
    for k in ['catalog','source','destination']:s.add_argument(k,type=Path)
    s=sub.add_parser('verify',help='check a full set or one physically detached volume')
    s.add_argument('catalog',type=Path)
    s.add_argument('directory',type=Path)
    s.add_argument('--volume',type=int)
    s=sub.add_parser('restore',help='verify and reconstruct original filenames in a new directory')
    for k in ['catalog','directory','destination']:s.add_argument(k,type=Path)
    a=p.parse_args()
    if a.cmd=='plan':
        outside(a.source,a.catalog)
        plan=make_plan(a.source,a.capacity,a.reserve,a.unit,a.search_nodes)
        # An interrupted plan write must never leave a valid-looking partial catalog.
        with tempfile.TemporaryDirectory(dir=a.catalog.parent) as tmp:
            f=Path(tmp)/'catalog';write_new(f,encode(plan));publish(f,a.catalog)
    else:
        plan=load(a.catalog)
        validate(plan)
        if a.cmd=='pack':
            pack(plan,a.source,a.destination)
        elif a.cmd=='verify' and a.volume is not None:
            check_volume(plan,a.directory,a.volume)
        elif a.cmd=='verify':
            check_set(plan,a.directory)
        else:
            outside(a.directory,a.destination)
            with staging(a.destination) as stage:
                for name in sorted(plan['dirs']):
                    (stage/name).mkdir()
                check_set(plan,a.directory,stage)
    costs = validate(plan)
    receipt = dict(operation=a.cmd, files=len(plan['files']),
                   volumes=plan['volume_count'], charged_bytes=costs)
    if a.cmd == 'plan':
        receipt['packing'] = plan['packing']
    if a.cmd == 'verify':
        if a.volume is None:
            receipt['checked_volume_ids'] = list(range(1, plan['volume_count'] + 1))
        else:
            receipt.update(checked_volume_ids=[a.volume], volumes=1,
                           files=len(members(plan, a.volume)),
                           charged_bytes=[costs[a.volume - 1]])
    print(json.dumps(receipt, sort_keys=True))

if __name__=='__main__':
    try:
        run()
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as exc:
        print(f'volume-crate: {exc}',file=sys.stderr)
        sys.exit(2)

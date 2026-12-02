"""Independent wire writer, fresh CLI corruption checks and all-prefix state checks."""
from pathlib import Path
import json
import random
import struct
import sys
import zlib

from research_b_probe import cli, d, run

sys.path.insert(0, str(cli.parent))
import kiln


def body(ops):
    return json.dumps(ops, ensure_ascii=False, separators=(',', ':')).encode()


def header(seq, data):
    fields = struct.pack('>4sQII', b'JKT1', seq, len(data), zlib.crc32(data))
    return fields + struct.pack('>I', zlib.crc32(fields))


def complete(seq, data):
    head = header(seq,data)
    return head + data + b'JEND' + seq.to_bytes(8,'big') + head[-4:]


def main():
    p = d/'own-wire.jk'
    previous = complete(1, body([['set','vase','old']]))
    rng = random.Random(399)
    # Distinct Unicode ranges, supplementary planes, control escapes and quotes.
    alphabet = [chr(i) for i in (0, 1, 8, 9, 10, 13, 27, 31, 32, 34, 47, 92, 127,
                                  128, 0x7ff, 0x800, 0xd7ff, 0xe000, 0xffff, 0x10000, 0x10ffff)]
    count = 0
    for _ in range(18):
        key = ''.join(rng.choices(alphabet,k=rng.randint(1,7)))
        text = ''.join(rng.choices(alphabet,k=rng.randint(1,15)))
        data = body([['set',key,text],['set','vase','fired']])
        following = complete(2,data)
        for end in range(1,len(following)):
            p.write_bytes(previous+following[:end])
            item = kiln.inspect(p)
            assert (item.status,item.valid_end,item.state)==('torn_tail',len(previous),{'vase':'old'}),end
            count+=1
        p.write_bytes(previous+following)
        assert run('inspect',p)[1]['state']=={'vase':'fired',key:text}

    canon = body([['set','new','new value']])
    goodheader = header(2,canon)
    bad_payload = [
        goodheader[:12] + bytes(4), goodheader + b'[!', goodheader + b'[["SET"',
        goodheader + b'[["del",""',
        # CRC matches a unique syntax-invalid completion with up to 4 missing bytes.
        *(header(2,canon[:-n]+b'@'*n)+canon[:-n] for n in (1,2,3,4))]
    for damage in bad_payload:
        before=previous+damage
        p.write_bytes(before)
        code,r=run('inspect',p)
        assert (code,r['state'],r['valid_end'])==(4,{'vase':'old'},len(previous))
        for op in ('repair','compact','append'):
            assert run(op,p,[['del','vase']] if op=='append' else None)[0]==2
            assert p.read_bytes()==before
    print('genuine_suffix_cuts',count,'complete_wire_transactions',18,
          'contradictory_suffixes',len(bad_payload),'mutations_refused_with_exact_bytes',len(bad_payload)*3)


if __name__=='__main__':
    main()

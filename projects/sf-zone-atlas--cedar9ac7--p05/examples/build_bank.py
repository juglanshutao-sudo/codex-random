"""Create an original, playable two-layer SF2 teaching bank, using no assets."""
from math import pi, sin
from pathlib import Path
from struct import pack


def chunk(tag, content):
    return tag + pack("<I", len(content)) + content + bytes(len(content) % 2)


def group(kind, *members):
    return chunk(b"LIST", kind + b"".join(members))


def rec(fmt, rows):
    return b"".join(pack("<" + fmt, *row) for row in rows)


def build():
    info = group(b"INFO", chunk(b"ifil", pack("<HH",2,1)), chunk(b"isng",b"EMU8000\0"),
                 chunk(b"INAM", b"Two reeds\0"))
    data, headers = [], []
    samples = 512
    for i, label in enumerate([b"Air reed",b"Buzz reed"]):
        offset = len(data)
        for j in range(samples):
            phase = j*2*pi/64
            data.append(round(9000*(sin(phase)+i*0.2*sin(3*phase))))
        data.extend([0]*46)
        headers.append((label,offset,offset+samples,offset+64,offset+448,22050,65,0,0,1))
    headers.append((b"EOS",0,0,0,0,0,0,0,0,0))
    sdta = group(b"sdta",chunk(b"smpl",pack(f"<{len(data)}h",*data)))
    pgen=[(44,10+(120<<8)),(43,60+(88<<8)),(41,0),(0,0)]
    igen=[(43,48+(84<<8)),(44,1+(90<<8)),(54,1),(53,0),
          (43,70+(92<<8)),(44,70+(127<<8)),(54,1),(53,1),(0,0)]
    hydra = [
        (b"phdr","20sHHHIII",[(b"Reed crossing",0,0,0,0,0,0),(b"EOP",0,0,2,0,0,0)]),
        (b"pbag","HH",[(0,0),(1,0),(3,0)]),(b"pmod","HHhHH",[(0,0,0,0,0)]),
        (b"pgen","HH",pgen),(b"inst","20sH",[(b"Two reeds",0),(b"EOI",3)]),
        (b"ibag","HH",[(0,0),(1,0),(4,0),(8,0)]),(b"imod","HHhHH",[(0,0,0,0,0)]),
        (b"igen","HH",igen),(b"shdr","20sIIIIIBbHH",headers)]
    return chunk(b"RIFF",b"sfbk"+info+sdta+group(b"pdta",*(chunk(k,rec(f,r)) for k,f,r in hydra)))


if __name__=="__main__":
    Path(__file__).with_name("two-reeds.sf2").write_bytes(build())

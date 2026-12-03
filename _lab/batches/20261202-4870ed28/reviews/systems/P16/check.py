from bisect import bisect_right
from collections import Counter
import json,math,random,struct,sys,zlib
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'P13'))
from support import setup,cli

here=Path(__file__).resolve().parent;src=setup(here)
L=2**23; head=struct.Struct('<4sBBHIII'); u32=struct.Struct('<I')
def crc(b): return u32.pack(zlib.crc32(b))

def independent_encode(raw,p,model):
    total=2**p; state=L; stack=[]
    for b in raw[::-1]:
        start=sum(v for s,v in model.items() if s<b);f=model[b]
        # Try the full state, then its successively shortened base-256 prefixes;
        # accept the first prefix whose encoded state is in the normalized interval.
        for removed in range(3):
            x=state//(256**removed); image=(x//f)*total+start+x%f
            if L<=image<256*L:
                stack.extend((state//256**j)%256 for j in range(removed)); state=image;break
        else:raise AssertionError('no normalized image')
    payload=bytes(reversed(stack));data=head.pack(b'RNS1',p,0,len(model),len(raw),len(payload),state)
    for s,f in sorted(model.items()):data+=struct.pack('<BH',s,f)
    data+=payload+crc(raw);return data+crc(data)

def independent_decode(data):
    magic,p,flags,k,n,side,state=head.unpack_from(data);assert magic==b'RNS1' and flags==0
    assert data[-4:]==crc(data[:-4]); pairs=list(struct.iter_unpack('<BH',data[20:20+3*k]));offset=20+3*k
    symbols=[s for s,_ in pairs]; ends=[];v=0
    for _,f in pairs:v+=f;ends.append(v)
    output=bytearray();events=[];pos=0
    for i in range(n):
        block,slot=divmod(state,2**p);j=bisect_right(ends,slot);s=symbols[j];f=pairs[j][1];base=ends[j]-f
        inverse=block*f+slot-base;t=inverse;start=pos
        while t<L:t=t*256+data[offset+pos];pos+=1
        events.append(dict(index=i,symbol=s,state=state,slot=slot,base=base,freq=f,inverse=inverse,side_offset=start,refill=data[offset+start:offset+pos].hex(),next=t));state=t;output.append(s)
    assert state==L and pos==side and data[-8:-4]==crc(output);return bytes(output),events,pairs

with TemporaryDirectory(dir=here) as work:
    raw=Path(work)/'sample.bin'; target=Path(work)/'frame.rns'; out=Path(work)/'restored.bin'
    rng=random.Random(6416)
    sample=bytes(rng.choices([0,1,126,254],weights=[9,5,3,1],k=587))+bytes([255,2,255,2]);raw.write_bytes(sample)
    print('reviewer binary generated: seed=6416; last four bytes ff02ff02')
    for p in [3,5,9,15]:
        assert cli(src,'run.py','pack',raw,target,'--bits',str(p)).returncode==0
        frame=target.read_bytes(); recovered,events,pairs=independent_decode(frame);assert recovered==sample
        counts=Counter(sample);extra=2**p-len(counts); fractions={s:divmod(extra*n,len(sample)) for s,n in counts.items()}
        missing=extra-sum(x[0] for x in fractions.values());winners=sorted(counts,key=lambda b:(-fractions[b][1],b))[:missing]
        assert dict(pairs)=={s:1+div+(s in winners) for s,(div,rem) in fractions.items()}
        r=cli(src,'run.py','trace',target,'--start','133','--steps','56'); assert r.returncode==0
        assert json.loads(r.stdout)['transitions']==events[133:189]
        own=independent_encode(sample,p,dict(pairs));assert own==frame
        modelbits=sum(-n*math.log2(dict(pairs)[s]/2**p) for s,n in counts.items())
        print('bits',p,'frame',len(frame),'model',pairs,'side',len(frame)-28-3*len(pairs),'ideal model bits',round(modelbits,4),'independent encoder byte-identical, 56 reference transitions exact')
    custom={0:1,11:1,47:19,255:32747}; message=b'\0'*27+bytes([47,255,11,0])*5;foreign=independent_encode(message,15,custom)
    target.write_bytes(foreign);r=cli(src,'run.py','unpack',target,out);assert r.returncode==0 and out.read_bytes()==message
    decoded,events,pairs=independent_decode(foreign);print('foreign frame',foreign.hex(),'raw',decoded.hex(),'2-byte refills',sum(len(e['refill'])==4 for e in events))
    r=cli(src,'run.py','trace',target,'--start','48','--steps','1'); report=json.loads(r.stdout);print('past EOF: return',r.returncode,'raw count',report['decoded_bytes'],'transitions',report['transitions'],'metadata fields',list(report))
    original=target.read_bytes();out.write_bytes(b'KEEP');
    for label in ('model-order','raw-crc','truncated','added','seed','side-byte'):
        data=bytearray(original)
        if label=='model-order':data[20]=data[23]
        elif label=='raw-crc':data[-8]^=1
        elif label=='truncated':data=data[:-1]
        elif label=='added':data+=b'Z'
        elif label=='seed':data[16:20]=u32.pack(0)
        elif label=='side-byte':data[32]^=1
        if label in ('model-order','raw-crc','seed','side-byte'):data[-4:]=crc(data[:-4])
        target.write_bytes(data);print(label);r=cli(src,'run.py','unpack',target,out);assert r.returncode==2 and out.read_bytes()==b'KEEP'
    print('all six corrupted streams preserved existing output')

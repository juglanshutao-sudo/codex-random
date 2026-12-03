"""Parse exported VCD value changes, reconstruct each rising edge independently."""
import json
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
def run_case(filename,i,j):
    data=json.loads((root/filename).read_text())
    a,b=data["A"],data["B"]
    text=subprocess.check_output(["node","trace.js",filename,"--vcd",str(i),str(j)],cwd=root,text=True)
    widths,values,frames={},{},[]
    timestamp=None
    def sample():
        if timestamp is not None and timestamp%10==5:
            assert values["clk"]==1
            frames.append(dict(ns=timestamp,**values))
    for line in text.splitlines():
        if line.startswith("$var"):
            _,_,bits,idcode,name,_=line.split()
            widths[idcode]=(name,int(bits))
        elif line.startswith("#"):
            sample()
            timestamp=int(line[1:])
        elif line.startswith(("0","1","b")):
            if line[0]=="b":
                bits,idcode=line[1:].split()
            else:
                bits,idcode=line[0],line[1:]
            name,width=widths[idcode]
            value=None if bits=="x" else int(bits,2)
            if name in ("tick","acc","a_value","b_value") and value is not None and value >= 1<<(width-1):
                value-=1<<width
            values[name]=value
    sample()
    m,k,n=len(a),len(b),len(b[0])
    rs=[r+d for r,d in enumerate(data["rowOffsets"])]
    cs=[c+d for c,d in enumerate(data["colOffsets"])]
    start=min(0,*rs,*cs)
    end=max(m+n+k-3,max(rs)+k+n-2,max(cs)+k+m-2)
    assert [f["tick"] for f in frames]==list(range(start,end+1))
    acc=0
    for f in frames:
        t=f["tick"]
        ka=t-i-j-data["rowOffsets"][i]
        kb=t-i-j-data["colOffsets"][j]
        va,vb=0<=ka<k,0<=kb<k
        expected=t-i-j
        assert f["ns"]==10*(t-start)+5
        assert [f["a_valid"],f["a_k"],f["a_row"],f["a_value"]]==[va,ka if va else None,i if va else None,a[i][ka] if va else None]
        assert [f["b_valid"],f["b_k"],f["b_col"],f["b_value"]]==[vb,kb if vb else None,j if vb else None,b[kb][j] if vb else None]
        assert f["ideal_valid"]==(0<=expected<k)
        assert f["ideal_k"]==(expected if 0<=expected<k else None)
        assert f["cross_k"]==(va and vb and ka!=kb)
        assert f["mac_en"]==(va and vb)
        if va and vb:acc+=a[i][ka]*b[kb][j]
        assert f["acc"]==acc
    return {"case":filename,"pe":[i,j],"edges":len(frames),"first":frames[0],"finalAccumulator":acc,
            "crossTicks":[f["tick"] for f in frames if f["cross_k"]]}
print(json.dumps([run_case("examples/coincidence.json",1,0),run_case("examples/negative-wave.json",0,0),
    run_case("examples/negative-wave.json",1,1),run_case("examples/iris.json",1,0)],indent=2))

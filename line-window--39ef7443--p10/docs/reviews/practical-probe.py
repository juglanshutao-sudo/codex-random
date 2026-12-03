"""Replay real CLI files with an independent forward-Doppler bisection oracle."""
import json
import subprocess
import sys
import tempfile
from decimal import Decimal as D, getcontext
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
getcontext().prec=90
C=D("299792.458")


def cli(path):
    return subprocess.run([sys.executable,str(ROOT/"line_window.py"),str(path),"--json"],
                          capture_output=True,text=True)


def hz_for(rest,v,conv):
    def velocity(f):
        if conv=="radio":return C*(rest-f)/rest
        if conv=="optical":return C*(rest-f)/f
        return C*(rest*rest-f*f)/(rest*rest+f*f)
    low,high=rest/2,rest*2
    for _ in range(220):
        mid=(low+high)/2
        if velocity(mid)>v:low=mid
        else:high=mid
    return (low+high)/2


def parse(path):
    return json.loads(Path(path).read_text(),parse_float=D,parse_int=D)


def cards(path):
    raw=Path(path).read_bytes()
    lines=raw.decode('ascii',errors='replace').splitlines() if raw.startswith(b'SIMPLE  = T\n') else [
          raw[i:i+80].decode('ascii',errors='replace') for i in range(0,len(raw),80)]
    header={}
    for line in lines:
        if line.startswith("END "):break
        if line[8:10]=="= ":
            header[line[:8].strip()]=line[10:].strip().split(" /")[0].strip().strip("'").strip()
    return header


with tempfile.TemporaryDirectory() as temp:
    scratch=Path(temp)/"case.json"
    for name in ("3c353","hi4pi"):
        path=ROOT/"examples"/(name+".json")
        raw=parse(path); r=cli(path)
        assert r.returncode==0,r.stderr
        result=json.loads(r.stdout,parse_float=D)
        rest=raw["rest_hz"]; edges=raw["axis"]["edges"]
        assert len(result["channels"])==len(edges)-1==19
        print(name,"exported provenance field", "provenance" in result,"exported channel fields",list(result["channels"][0]))
        for window in raw["windows"]:
            key=window["name"];v0,v1=window["km_s"]
            lo,hi=hz_for(rest,v1,key),hz_for(rest,v0,key)
            errs=[]
            for i,ch in enumerate(result["channels"]):
                low,high=sorted(edges[i:i+2])
                val=max(0,min(hi,high)-max(lo,low))/(high-low)
                errs.append(abs(val-ch["fractions"][key]))
            assert max(errs)<D("2e-15")
            full=sum(ch["fractions"][key]==1 for ch in result["channels"])
            partial=[ch["index"] for ch in result["channels"] if 0<ch["fractions"][key]<1]
            print(name,key,"full",full,"partial",partial,"max overlap error",f"{max(errs):.2E}")
        if len(sys.argv)==3:
            h=cards(sys.argv[1 if name=="3c353" else 2])
            rp,rv,step=map(D,[h["CRPIX3"],h["CRVAL3"],h["CDELT3"]])
            ids=raw["provenance"].get("native_edge_indices_descending",range(215,235))
            rebuilt=[]
            for j in ids:
                axis=rv+(D(j)+D(".5")-rp)*step
                rebuilt.append(axis if h["CTYPE3"]=="FREQ" else D(h["RESTFRQ"])*(1-axis/(C*1000)))
            e=max(abs(a-b) for a,b in zip(rebuilt,edges))
            assert e < D("3e-7") and h["SPECSYS"]==result["frame"] and rest==D(h["RESTFRQ"])
            print("original primary WCS",h["CTYPE3"],h["CUNIT3"],h["SPECSYS"],"20 half-pixel boundaries max Hz error",e)
    def case(raw):
        scratch.write_text(raw)
        r=cli(scratch)
        return r.returncode,json.loads(r.stdout,parse_float=D) if r.returncode==0 else r.stderr.strip()

    template='{"line":"precision","rest_hz":REST,"axis":{"frame":"LSRK","unit":"Hz","edges":EDGES},"windows":[{"name":"x","frame":"LSRK","convention":"radio","km_s":VELOC}]}'
    def make(rest,edges,vel):
        return template.replace('REST',rest).replace('EDGES',edges).replace('VELOC',vel)
    raw=make("1000000000.0000000001","[1000000000.0000000000,1000000000.0000000001,1000000000.0000000002]","[-1,0]")
    code,r=case(raw)
    assert code==0
    for ch in r["channels"]:print("sub-ULP physical bin",ch["index"],"output Hz",ch["hz"],"weight",ch["fractions"]["x"])
    raw=make("299792458","[299792457,299792458]","[0,0.0005]")
    raw=raw[:-2]+',{"name":"y","frame":"LSRK","convention":"radio","km_s":[0,0.00050000000000000000001]}]}'
    code,r=case(raw);assert code==0
    print("unequal fractions, difference 1e-20, exported",r["channels"][0])
    raw=make("1","[1,2]","[-10,0]")
    for label,data in (("frame mismatch",raw.replace('"frame":"LSRK"', '"frame":"HELIOCEN"',1)),
                       ("unit typo",raw.replace('"Hz"','"m/s"')),("invalid JSON","{"),
                       ("at c",raw.replace("[-10,0]","[0,299792.458]")),
                       ("just below c",raw.replace("[-10,0]","[0,299792.4579999999999999999]")),
                       ("duplicate frame",raw.replace('"frame":"LSRK"','"frame":"BARYCENT","frame":"LSRK"',1))):
        code,r=case(data)
        print(label,"exit",code, "accepted" if code==0 else r)

with tempfile.TemporaryDirectory() as temp:
    scratch=Path(temp)/"domains.json"
    for conv,v,expected in [
        ("optical","[-299792.458,0]",2),
        ("optical","[-299792.4579999999999999999,0]",0),
        ("relativistic","[-299792.458,0]",2),
        ("relativistic","[-299792.4579999999999999999,0]",0),
        ("relativistic","[0,299792.458]",2),
        ("relativistic","[0,299792.4579999999999999999]",0),
    ]:
        code,r=case(make("1","[1,2]",v).replace('"radio"',json.dumps(conv)))
        assert code==expected
        print("domain",conv,v,code,r["windows"]["x"]["hz"] if code==0 else r)
    refs=[]
    for unit,edges in (("Hz","[999,1000,1001]"),("kHz","[0.999,1,1.001]"),
                       ("MHz","[0.000999,0.001,0.001001]"),("GHz","[0.000000999,0.000001,0.000001001]")):
        code,r=case(make("1000",edges,"[-1,1]").replace('"unit":"Hz"',f'"unit":"{unit}"'))
        assert code==0
        refs.append(r["channels"])
    assert all(x==refs[0] for x in refs)
    print("Hz kHz MHz GHz axis equivalence OK")

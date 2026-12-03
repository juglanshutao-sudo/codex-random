import json,pathlib,subprocess,tempfile
from decimal import Decimal
def cmd(route,*args):
    return json.loads(subprocess.check_output(["python","-B","station.py",str(route),*map(str,args)]))
def decimal(tick):
    return str(Decimal(tick)/1000000) if tick%1000000==0 else f"{tick/1000000:.6f}"
def mark(s,unit):
    whole,rem=s.lstrip("-").split("+")
    return (-1 if s.startswith("-") else 1)*int((Decimal(whole)*unit+Decimal(rem))*1000000)
with tempfile.TemporaryDirectory() as td:
    route=pathlib.Path(td)/"probe.json"
    for unit in [100,1000]:
        for sign in [1,-1]:
            start=sign*99999999999999
            route.write_text(json.dumps(dict(name="boundary",unit="ft",interval=unit,length="2",start=str(start),direction="inc" if sign>0 else "dec",equations=[])))
            sta=cmd(route,"forward","1")["results"][0]["station"]
            rows=cmd(route,"inverse","--",sta)["results"]
            assert rows[0]["raw"]=="1"
            print("roundtrip",unit,sign,sta)
    eq=[dict(raw=decimal(4),back=decimal(4),ahead=decimal(-4),direction="inc"),dict(raw=decimal(8),back="0",ahead="0",direction="dec"),dict(raw=decimal(12),back=decimal(-4),ahead=decimal(8),direction="inc")]
    route.write_text(json.dumps(dict(name="micro",unit="m",interval=100,length=decimal(16),start="0",direction="inc",equations=eq)))
    coverage=cmd(route,"coverage")["ranges"]
    raw={k:set() for k in range(-4,13)}
    for x in range(17):
        if x<=4:raw[x].add(x)
        if 4<=x<=8:raw[x-8].add(x)
        if 8<=x<=12:raw[8-x].add(x)
        if 12<=x<=16:raw[x-4].add(x)
    for k,expected in raw.items():
        hits=[]
        for row in coverage:
            a,b=mark(row["from_station"],100),mark(row["to_station"],100)
            if (a<k or a==k and row["from_included"]) and (k<b or b==k and row["to_included"]):hits.append(row)
        assert len(hits)==1 and hits[0]["position_count"]==len(expected)
        got=cmd(route,"inverse","--",decimal(k))["results"]
        assert {int(Decimal(r["raw"])*1000000) for r in got if "raw" in r}==expected
    print("all 17 micro-unit markers, 17 raw positions, gap 5..7, overlapping segments and coincident turning-point witnesses verified from independent piecewise oracle")

"""New EOF reduce/reduce grammar with a repeatable nonterminal prefix. Run real Bison."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

project = Path(sys.argv[1]).resolve()
rules=[["S",["L","A"]],["S",["L","B"]],["L",["P"]],["L",["P","L"]],
       ["P",["op","cl"]],["A",["atom"]],["B",["atom"]]]
tokens=["op","cl","atom"]
with tempfile.TemporaryDirectory() as temporary:
    work = Path(temporary)
    grammar = work / "review.json"
    grammar.write_text(json.dumps(dict(start="S",tokens=tokens,rules=rules)))
    src=work/"review.y"
    src.write_text("%define lr.default-reduction accepting\n%start S\n%token op cl atom\n%%\n"
                   +"\n".join(lhs+": "+" ".join(rhs)+" ;" for lhs,rhs in rules)+"\n")
    xml=work/"ref.xml"
    ref=subprocess.run(["bison","-Dlr.type=canonical-lr","--xml="+str(xml),"-o",str(work/"r.c"),str(src)],
                       capture_output=True,text=True,check=True)
    print("bison",ref.stderr)
    states = {int(s.get("number")):s for s in ET.parse(xml).findall(".//automaton/state")}
    def transition(n, s):
        node = states[n].find(f".//transition[@symbol='{s}']")
        return int(node.get("state")) if node is not None else None
    def reductions(n, s):
        return sorted(int(v.get("rule")) for v in states[n].findall(".//reduction")
                      if v.get("symbol")==s and v.get("rule")!="accept")
    def bison_run(prefix):
        stack, pos, steps = [0], 0, []
        for _ in range(100):
            look = prefix[pos] if pos<len(prefix) else "$end"
            shift, reduce = transition(stack[-1],look), reductions(stack[-1],look)
            if len(reduce)+(shift is not None) != 1:
                return stack, pos, steps, reduce
            if shift is not None:
                steps.append(("shift",look))
                stack.append(shift)
                pos += 1
            else:
                number=reduce[0]
                steps.append(("reduce",number))
                lhs,rhs=rules[number-1]
                if rhs: del stack[-len(rhs):]
                stack.append(transition(stack[-1],lhs))
        raise AssertionError("reference timed out")
    def mirror(*args, optimized=False):
        result=subprocess.run([sys.executable,*(["-OO"] if optimized else []),"-B",project/"mirror.py",
                               grammar,*args],capture_output=True,text=True)
        return result.returncode, json.loads(result.stdout) if result.stdout else result.stderr
    code, doc = mirror("--json")
    assert code==0 and doc==mirror("--json",optimized=True)[1]
    for mode in ("canonical","lalr"):
        cells=doc["conflicts"][mode]
        assert len(cells)==1 and cells[0]["token"]=="$"
        ctx=cells[0]["contexts"][0]
        print(mode, "symbols",ctx["symbols"],"context",ctx["replay"])
        assert ctx["symbols"]==["L","atom"] and ctx["replay"]["prefix"]==["op","cl","atom"]
    source=ctx["source"]
    for prefix in (["op","cl","atom"],["op","cl"]*3+["atom"]):
        stack,pos,steps,reds=bison_run(prefix)
        code, actual=mirror("--replay-source",str(source),"--lookahead","$","--tokens",*prefix)
        assert code==0 and actual["status"]=="verified" and pos==len(prefix)==actual["position"]
        actual_steps=[(s["kind"],s["lookahead"] if s["kind"]=="shift" else s["value"])
                      for s in actual["steps"]]
        assert steps==actual_steps and reds==[6,7]==[a["value"] for a in actual["endpoint_actions"]]
        assert stack==[0,transition(0,"L"),transition(transition(0,"L"),"atom")]
        print("PASS Bison prefix",prefix,"steps",steps,"endpoint rules",reds)
    code, budget=mirror("--json","--max-witness-tokens","2")
    assert code==0 and budget["conflicts"]["canonical"][0]["contexts"][0]["replay"]["status"]=="token_budget"
    code, missing=mirror("--replay-source",str(source),"--lookahead","$","--tokens","atom")
    assert code==1
    print("PASS budget and rejected candidate",missing["status"])

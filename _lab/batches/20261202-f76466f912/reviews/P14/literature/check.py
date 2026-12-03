"""Usage: from reviewed project, python /path/to/check.py"""
import json
import pathlib
import subprocess as sp
import tempfile
def run(*args, stdin=None):
    return sp.run(["python","-B","dominion.py",*map(str,args)],input=stdin,text=True,capture_output=True)
with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d)
    source=pathlib.Path("examples/handshake.pg")
    for label,edit in [("original",[]),("priority",["--priority",3,5]),("reroute",["--edge",1,3,5])]:
        game=root/(label+".pg")
        sol=root/(label+".sol")
        game.write_text(run("edit",source,*edit).stdout if edit else source.read_text())
        s=run("solve",game)
        assert s.returncode==0
        sol.write_text(s.stdout)
        c=run("check",game,sol)
        assert c.returncode==0
        print(label,"re-opened saved certificate",c.stdout.strip())
    c=run("check",source,"examples/bad-policy.sol")
    g=json.loads(c.stdout)
    assert c.returncode==1 and g["prefix"][-1]==g["cycle"][0]==g["cycle"][-1]
    print("changed strategy",c.returncode,g)
    print("budget",run("solve",source,"--max-calls",1).returncode)
    for pref,game in [("min/max","0 8 0 1;\n1 3 1 1;\n"),("partial","0 0 0 9;\n")]:
        r=run("solve","-",stdin=game)
        print(pref,r.returncode,r.stdout.strip() or r.stderr.strip())
    for char in ["\u0085","\u2028","\u2029"]:
        game=root/"text.pg"
        game.write_text("parity 0;\n0 0 0 0 "+json.dumps("确认"+char+"等待")+";\n")
        a=run("solve",game)
        b=run("edit",game,"--priority",0,1)
        game.write_text(b.stdout)
        c=run("solve",game)
        print("label",hex(ord(char)),a.returncode,b.returncode,c.returncode,c.stderr.strip())

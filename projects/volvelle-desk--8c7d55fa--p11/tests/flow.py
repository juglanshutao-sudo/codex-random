"""Execute the normal author workflow from a clean scratch directory."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)

        def cli(*args,code=0):
            p=subprocess.run([sys.executable,str(ROOT/"volvelle.py"),*map(str,args)],cwd=work,text=True,capture_output=True)
            last=(p.stdout+p.stderr).strip().splitlines()[-1]
            print(" ".join(str(a).replace(str(ROOT)+"/","") for a in args),"=>",p.returncode,last.replace(str(ROOT)+"/",""))
            assert p.returncode==code,p.stderr

        source=ROOT/"examples/cabinet.json"
        cli("edit",source,"--set",3,"盐白书纸","蓝匣 · 08 层","-o","v2.json")
        cli("edit","v2.json","--move",3,1,"-o","v3.json")
        cli("edit","v3.json","--add","朱墨手抄","红一","-o","v4.json")
        cli("edit","v4.json","--drop",9,"-o","v5.json")
        cli("edit","v5.json","--undo","-o","v6.json")
        assert json.loads((work/"v6.json").read_text()) == json.loads((work/"v4.json").read_text())
        cli("edit","v6.json","--drop",9,"-o","ready.json")
        cli("build","ready.json","-o","packet")
        cli("check","packet")
        rows=json.loads((work/"packet"/"proof.json").read_text())
        assert rows[0]["key"]=="盐白书纸" and rows[0]["value"]=="蓝匣 · 08 层"
        assert json.loads((work/"packet/source.json").read_text())==json.loads((work/"ready.json").read_text())
        cli("edit",source,"--add","云母描图","X","-o","invalid.json",code=2)
        assert not (work/"invalid.json").exists()
        cli("build","ready.json","-o","packet",code=2)
        cli("edit",source,"--set",2,"苔绿棉纸","绿"*90,"-o","oversize.json")
        cli("build","oversize.json","-o","bad",code=2)
        assert not (work/"bad").exists()
        print("PASS · 另存、移动、增删、撤销、重开印件、出错恢复均符合预期")


if __name__=="__main__":
    main()

"""Black-box tests for the two irreversible-holdout counterexamples and portable replay."""
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image

import deep
from verify import command, s


def snapshot(path):
    return (np.load(path/"linear.npy")[0,0].tolist(),
            list(Image.open(path/"flat.png").getpixel((0,0))),
            json.loads((path/"trace.json").read_text()))


def check():
    result={}
    with tempfile.TemporaryDirectory() as temp:
        t=Path(temp)
        card,fence=t/"card.json",t/"fence.json"
        deep.write(card,1,1,[[s("card",1,[1,0,0,1])]])
        deep.write(fence,1,1,[[s("fence",2,[0,0,0,1])]])
        command("compose",card,"--holdout",fence,"--at",0,0,"-o",t/"front")
        command("compose",card,"--holdout",fence,"--move","card",2,"--at",0,0,"-o",t/"back-direct")
        command("edit",t/"front","--move","card",2,"--at",0,0,"-o",t/"back")
        # The source card is now entirely absent from the merged product.
        assert deep.read(t/"back/merged.deep.json.gz")[2] == [[]]
        err=command("compose",t/"back/merged.deep.json.gz","--move","card",-2,"-o",t/"bad",success=False)
        assert "baked holdouts" in err.stderr and "edit SESSION" in err.stderr
        assert not (t/"bad").exists()
        # Relocate the bundle and delete the only original input paths before restoring.
        moved=t/"relocated"/"back"
        moved.parent.mkdir()
        (t/"back").rename(moved)
        card.unlink()
        fence.unlink()
        command("edit",moved/"session.json","--move","card",-2,"--at",0,0,"-o",t/"restored")
        for name,actual,direct,expected in [
            ("front_to_back",moved,t/"back-direct",[0,0,0,0]),
            ("back_to_front",t/"restored",t/"front",[1,0,0,1]),
        ]:
            rgba,png,trace=snapshot(actual)
            direct_rgba,direct_png,direct_trace=snapshot(direct)
            assert rgba==direct_rgba==expected and png==direct_png
            assert trace["steps"]==direct_trace["steps"] and trace["holdout_depth"]==2
            result[name]=dict(rgba=rgba,png=png,holdout_depth=trace["holdout_depth"],
                              visible_steps=len(trace["steps"]),direct_max_error=0.)
        # Proposed ray, full export and a direct build must agree, including a hidden source.
        report=json.loads(command("probe",moved,0,0,"--move","card",-2,"--json").stdout)
        trace=snapshot(t/"restored")[2]
        assert report["before"]==trace["before_edit"]
        assert all(trace[k]==v for k,v in report["after"].items())
        assert report["before"]["candidates"][0]["holdout_test"]=="removed"
        assert report["after"]["candidates"][0]["holdout_test"]=="kept"
        assert report["delta_linear_rgba"]==[1,0,0,1]
        assert json.loads(command("trace",moved/"merged.deep.json.gz",0,0,"--json").stdout
                          )["product"]["holdout_applied"]
        command("probe",moved,0,0,"--move","typo",2,success=False)
        command("probe",moved,1,0,success=False)
        result["probe_export_match"]=True
        # New insertions are clipped against the retained fence.
        new=t/"film.json"
        deep.write(new,1,1,[[s("film",.5,[0,.25,0,.5])]])
        command("edit",moved,"--add",new,"--at",0,0,"-o",t/"inserted")
        rgba,_,_=snapshot(t/"inserted")
        assert rgba==[0,.25,0,.5]
        result["inserted_rgba"]=rgba
        command("edit",moved,"--move","fence",2,"--at",0,0,"-o",t/"mask-moved")
        assert snapshot(t/"mask-moved")[0]==[1,0,0,1]
        asset=next((moved/"sources").iterdir())
        asset.write_bytes(asset.read_bytes()+b" ")
        err=command("edit",moved,"-o",t/"bad",success=False)
        assert "SHA-256 mismatch" in err.stderr and not (t/"bad").exists()
        result["damaged_source_rejected"]=True
        legacy=t/"merged.deep.json.gz"
        deep.write(legacy,1,1,[[]])
        err=command("compose",legacy,new,"-o",t/"legacy",success=False)
        assert "no holdout history" in err.stderr and not (t/"legacy").exists()
        result["legacy_export_guard"]=True
    return result


if __name__=="__main__":
    print(json.dumps(check(),indent=2))

#!/usr/bin/env python3
"""Design, check, and print a tunnel book without a network connection."""
import argparse
import filecmp
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from model import DesignError, PAPERS, preflight
from press import make_kit, proof


def build(scene, paper, report, out):
    out = out.absolute()
    out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".tunnel-folio-",dir=out.parent) as tmp:
        staged = Path(tmp) / "kit"
        staged.mkdir()
        make_kit(scene,paper,report,staged/"print-kit.pdf")
        proof(scene,report,staged/"assembly.png")
        (staged/"sightlines.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        if out.exists():
            same = out.is_dir() and all((out/p.name).is_file() and filecmp.cmp(p,out/p.name,shallow=False)
                                        for p in staged.iterdir())
            if not same:
                raise DesignError(f"destination already exists with different contents: {out}. Choose a new directory.")
            return
        staged.rename(out)


def main(args=None):
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    for cmd,desc in [("check","calculate scores, frame margins and target visibility"),("build","write a vector print kit, proof image and sightline report")]:
        p=commands.add_parser(cmd,help=desc)
        p.add_argument("scene",type=Path,help="editable scene JSON")
        p.add_argument("--paper",choices=PAPERS,default="A4")
        p.add_argument("--strict",action="store_true",help="exit 2 if a sightline warning occurs")
        if cmd=="build": p.add_argument("--out",type=Path,required=True,help="new output directory")
    a=parser.parse_args(args)
    try:
        scene=json.loads(a.scene.read_text(encoding="utf8"))
        report=preflight(scene,a.paper)
        print(f"{scene['title']} | {len(scene['layers'])} cards | 2 rails, each {report['rail_flat_mm']:.2f} mm")
        for view in report["views"]:
            values=", ".join(f"{t['name']} {t['visible_pct']:g}%" for t in view["targets"])
            print(f"{view['view']:>6}   leak {view['leaked_rays']}/{view['aperture_rays']} ({view['light_leak_pct']:.6g}%)   {values}")
        for warning in report["warnings"]: print("warning:",warning,file=sys.stderr)
        if a.strict and report["warnings"]: return 2
        if a.command=="build":
            build(scene,a.paper,report,a.out)
            print(f"Kit: {a.out.absolute()}")
        return 0
    except (DesignError,OSError,UnicodeError,json.JSONDecodeError) as exc:
        print(f"Tunnel Folio: {exc}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())

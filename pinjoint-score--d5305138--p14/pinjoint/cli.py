"""Command-line authoring; read JSON once, validate, and save complete new recipes."""
from __future__ import annotations
import argparse
import copy
import json
import math
import sys
from pathlib import Path
from . import __version__
from .score import ScoreError, load, save, validate, set_key, delete_key, get_track
from .templates import make_template
from .engine import sample,evaluate
from .audit import audit
from .export import export_score,reopen_export
from .render import build_scene
from . import composition_cli


def _write_options(p):
    p.add_argument("--out",required=True,help="Write a new score to this JSON file")
    p.add_argument("--force",action="store_true",help="Explicitly permit replacing this output")


def parser():
    p=argparse.ArgumentParser(prog="pinjoint",description="Author paper puppets with readable scores, constrained IK and contact locks.")
    p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="command",required=True)
    init=sub.add_parser("init",help="Create an editable original score")
    init.add_argument("output"); init.add_argument("--template",choices=["wave","bow","step"],default="wave"); init.add_argument("--force",action="store_true")
    ins=sub.add_parser("inspect",help="Show rig, tracks, contacts and frame range")
    ins.add_argument("score")
    key=sub.add_parser("key",help="Add or replace a target/root/rotation key")
    key.add_argument("score"); key.add_argument("--track",required=True); key.add_argument("--time",type=float,required=True)
    key.add_argument("--value",type=float,nargs="+",required=True); key.add_argument("--curve",choices=["linear","smooth","smoother","hold"],default="smooth"); _write_options(key)
    delete=sub.add_parser("key-delete",help="Delete a key (the mandatory time-zero key cannot be removed)")
    delete.add_argument("score"); delete.add_argument("--track",required=True); delete.add_argument("--time",type=float,required=True); _write_options(delete)
    contact=sub.add_parser("contact",help="Add/replace a contact interval at a chain/start pair")
    contact.add_argument("score"); contact.add_argument("--chain",required=True); contact.add_argument("--start",type=float,required=True); contact.add_argument("--end",type=float,required=True)
    contact.add_argument("--point",type=float,nargs=2,required=True); contact.add_argument("--label",default="Contact"); _write_options(contact)
    cd=sub.add_parser("contact-delete",help="Remove a contact by its inspect index")
    cd.add_argument("score"); cd.add_argument("--index",type=int,required=True); _write_options(cd)
    lim=sub.add_parser("limit",help="Set a joint limit and clamp its rest seed into that interval")
    lim.add_argument("score");lim.add_argument("--chain",required=True);lim.add_argument("--joint",type=int,required=True);lim.add_argument("--range",type=float,nargs=2,required=True);_write_options(lim)
    rig=sub.add_parser("rig",help="Edit a chain's rigid dimensions or a character's silhouette")
    rig.add_argument("score");rig.add_argument("--chain");rig.add_argument("--lengths",type=float,nargs="+");rig.add_argument("--anchor",type=float,nargs=2);rig.add_argument("--width",type=float)
    rig.add_argument("--name");rig.add_argument("--head-radius",type=float);rig.add_argument("--torso-height",type=float);_write_options(rig)
    stage=sub.add_parser("stage",help="Edit palette, paper texture and camera composition")
    stage.add_argument("score");stage.add_argument("--palette",choices=["paper","shadow","blueprint"]);stage.add_argument("--backdrop",choices=["arch","sun","plain"])
    stage.add_argument("--bounds",type=float,nargs=4);stage.add_argument("--size",type=int,nargs=2);stage.add_argument("--grain",type=float);stage.add_argument("--title");stage.add_argument("--priority",choices=["pins-first","root-first"]);_write_options(stage)
    check=sub.add_parser("check",help="Sample and independently audit score geometry")
    check.add_argument("score");check.add_argument("--fps",type=int);check.add_argument("--step-limit",type=float,default=.18);check.add_argument("--out")
    auditp=sub.add_parser("audit",help="Audit saved pose positions against their recipe")
    auditp.add_argument("export");auditp.add_argument("--step-limit",type=float,default=.18)
    render=sub.add_parser("render",help="Export an animation range with exact recipe, diagnostics and evidence")
    render.add_argument("score");render.add_argument("--out",required=True);render.add_argument("--start",type=float,default=0);render.add_argument("--end",type=float);render.add_argument("--fps",type=int)
    render.add_argument("--formats",default="svg,gif,mp4,sheet");render.add_argument("--diagnostic",action="store_true");render.add_argument("--loose-svg",action="store_true");render.add_argument("--force",action="store_true")
    frame=sub.add_parser("frame",help="Render a single PNG or SVG at an exact score time")
    frame.add_argument("score");frame.add_argument("--time",type=float,required=True);frame.add_argument("--out",required=True);frame.add_argument("--diagnostic",action="store_true");frame.add_argument("--force",action="store_true")
    replay=sub.add_parser("replay",help="Reopen an export and repeat its saved range/settings")
    replay.add_argument("export");replay.add_argument("--out",required=True);replay.add_argument("--force",action="store_true")
    composition_cli.add_parsers(sub)
    return p


def _print(value): print(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False))


def main(argv=None):
    args=parser().parse_args(argv)
    try:
        cmd=args.command
        if cmd in composition_cli.COMMANDS:
            _print(composition_cli.run(args))
            return 0
        if cmd=="init":
            save(make_template(args.template),args.output,overwrite=args.force)
            print(f"Created {args.output}; edit with `pinjoint key` or any JSON editor.")
            return 0
        if cmd=="replay":
            score,settings=reopen_export(args.export)
            manifest=export_score(score,args.out,overwrite=args.force,**settings)
            _print({"export":args.out,"frame_count":manifest["frame_count"],"audit_passed":manifest["audit_passed"]})
            return 0
        if cmd=="audit":
            score=load(Path(args.export)/"recipe.json")
            try: frames=json.loads((Path(args.export)/"poses.json").read_text(), parse_constant=lambda token: (_ for _ in ()).throw(ScoreError(f"poses.json: forbidden JSON number {token}")))
            except (OSError,json.JSONDecodeError) as e: raise ScoreError(f"Cannot read poses.json: {e}") from e
            report=audit(score,frames,step_limit=args.step_limit)
            _print(report)
            return 0 if report["passed"] else 1
        score=load(args.score)
        if cmd=="inspect":
            _print({"title":score.get("title"),"duration":score["duration"],"fps":score["fps"],"priority":score.get("contact_priority","pins-first"),
                    "rig":score["rig"],"tracks":{name:[{"time":k["time"],"value":k["value"],"curve":k.get("curve","smooth")} for k in get_track(score,name)] for name in ["root","rotation",*score["rig"]["chains"]]},
                    "contacts":[{"index":i,**c} for i,c in enumerate(score.get("contacts",[]))],"stage":score.get("stage",{})})
            return 0
        if cmd in ("key","key-delete"):
            if cmd=="key":
                if len(args.value)!=(1 if args.track=="rotation" else 2):
                    raise ScoreError("--value: rotation needs one angle; targets/root need x y")
                score=set_key(score,args.track,args.time,args.value[0] if args.track=="rotation" else args.value,args.curve)
            else: score=delete_key(score,args.track,args.time)
        elif cmd=="contact":
            contacts=score.setdefault("contacts",[])
            contacts[:]=[c for c in contacts if not(c["chain"]==args.chain and c["start"]==args.start)]
            contacts.append({"chain":args.chain,"start":args.start,"end":args.end,"point":args.point,"label":args.label})
            contacts.sort(key=lambda c:(c["start"],c["chain"]))
        elif cmd=="contact-delete":
            if not 0<=args.index<len(score.get("contacts",[])): raise ScoreError("contact index is outside the list; use inspect")
            del score["contacts"][args.index]
        elif cmd=="limit":
            c=score["rig"]["chains"].get(args.chain)
            if not c or not 0<=args.joint<len(c["lengths"]): raise ScoreError("Unknown chain/joint; joint indices start at 0")
            c["limits"][args.joint]=args.range
            c["rest"][args.joint]=max(args.range[0],min(args.range[1],c["rest"][args.joint]))
        elif cmd=="rig":
            if any(v is not None for v in (args.lengths,args.anchor,args.width)):
                if args.chain not in score["rig"]["chains"]: raise ScoreError("--chain is required for lengths, anchor or width")
                c=score["rig"]["chains"][args.chain]
                for field in ("lengths","anchor","width"):
                    value=getattr(args,field)
                    if value is not None: c[field]=value
            if args.name is not None: score["rig"]["name"]=args.name
            if args.head_radius is not None: score["rig"]["head_radius"]=args.head_radius
            if args.torso_height is not None: score["rig"]["torso_height"]=args.torso_height
        elif cmd=="stage":
            stage=score.setdefault("stage",{})
            for field in ("palette","backdrop","bounds","grain"):
                value=getattr(args,field)
                if value is not None: stage[field]=value
            if args.size is not None: stage["width"],stage["height"]=args.size
            if args.title is not None: score["title"]=args.title
            if args.priority is not None: score["contact_priority"]=args.priority
        elif cmd=="check":
            report=audit(score,sample(score,fps=args.fps),step_limit=args.step_limit)
            _print(report)
            if args.out:
                Path(args.out).parent.mkdir(parents=True,exist_ok=True)
                Path(args.out).write_text(json.dumps(report,indent=2)+"\n")
            return 0 if report["passed"] else 1
        elif cmd=="render":
            manifest=export_score(score,args.out,start=args.start,end=args.end,fps=args.fps,formats=args.formats.split(","),diagnostic=args.diagnostic,overwrite=args.force,loose_svg=args.loose_svg)
            _print({"export":args.out,"frame_count":manifest["frame_count"],"duration":manifest["encoded_duration"],"audit_passed":manifest["audit_passed"],"files":list(manifest["files"])})
            return 0
        elif cmd=="frame":
            t=args.time
            if not math.isfinite(t) or not 0<=t<=score["duration"]: raise ScoreError("time must be within the score duration")
            out=Path(args.out)
            if out.suffix.lower() not in {".png",".svg"}: raise ScoreError("frame output must end in .png or .svg")
            if out.exists() and not args.force: raise ScoreError(f"{out} exists; use --force to replace it")
            previous=None
            for i in range(int(math.ceil(t*score["fps"]-1e-10))): previous=evaluate(score,i/score["fps"],previous)
            pose=evaluate(score,t,previous)
            scene=build_scene(score,pose,diagnostic=args.diagnostic)
            out.parent.mkdir(parents=True,exist_ok=True)
            if out.suffix.lower()==".svg": out.write_text(scene.svg(),encoding="utf-8")
            else: scene.png(scale=2).save(out)
            print(f"Rendered {out} at score t={t:g}s")
            return 0
        validate(score)
        save(score,args.out,overwrite=args.force)
        print(f"Saved {args.out}; input unchanged unless you explicitly chose the same path with --force.")
        return 0
    except (ScoreError,OSError,ValueError) as e:
        print(f"pinjoint: {e}",file=sys.stderr)
        return 2

if __name__=="__main__": raise SystemExit(main())

"""Complete command-line allocation, freeze, reopen and export workflow."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
from . import __version__
from .core import DesignError, explain, normalize_spec, solve
from .io import atomic_write, comparison_csv, csv_text, freeze, read_json, read_spec, write_json
from .verify import verify_plan


def checked_plan(path):
    plan=read_json(path); report=verify_plan(plan)
    if not report["valid"]: raise DesignError("Frozen plan failed independent validation: "+"; ".join(report["errors"][:5]),"invalid_plan",report["errors"])
    return plan


def export_bundle(plan,directory,formats=("csv","svg","pdf"),order="row",force=False):
    report=verify_plan(plan)
    if not report["valid"]: raise DesignError("Refusing to export an invalid frozen plan.","invalid_plan",report["errors"])
    out=Path(directory)
    files={"plan.json":json.dumps(plan,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
           "validation.json":json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
           "candidates.csv":comparison_csv([("plan",plan)])}
    if "csv" in formats: files["wells.csv"]=csv_text(plan,order)
    if "svg" in formats or "pdf" in formats:
        from .render import atlas_pages,pdf_bytes
        pages=atlas_pages(plan)
        if "svg" in formats:
            for name,page in pages: files[name+".svg"]=page.svg(plan["spec"]["name"]+" / "+name)
        if "pdf" in formats: files["plate-atlas.pdf"]=pdf_bytes(pages)
    manifest_path=out/"exports.json"; previous_files=[]
    if manifest_path.exists():
        previous=read_json(manifest_path)
        if not isinstance(previous,dict) or previous.get("schema_version")!=1 or not isinstance(previous.get("files"),list):
            raise DesignError("Existing exports.json is malformed; choose a fresh output folder.")
        pattern=r"(?:plan\.json|validation\.json|candidates\.csv|wells\.csv|plate-atlas\.pdf|plate\.svg|audit\.svg|feasibility\.svg|manifest-[0-9]+\.svg|plate-detail-[0-9]+\.svg)"
        for item in previous["files"]:
            name=item.get("name") if isinstance(item,dict) else None
            if not isinstance(name,str) or not re.fullmatch(pattern,name): raise DesignError("Existing exports.json has an unsafe or unknown artifact name; choose a fresh output folder.")
            previous_files.append(name)
    conflicts=[str(out/name) for name in [*files,"exports.json"] if (out/name).exists()]
    if conflicts and not force: raise DesignError(f"Output bundle already contains {len(conflicts)} target file(s), beginning with {conflicts[0]}. Use another folder or --force.","output_exists")
    for name,data in files.items(): atomic_write(out/name,data,force)
    if "csv" in formats:
        final=verify_plan(plan,out/"wells.csv")
        if not final["valid"]: raise DesignError("Exported CSV failed independent validation.","invalid_export",final["errors"])
        write_json(out/"validation.json",final,True)
    manifest={"schema_version":1,"plan_sha256":plan["plan_sha256"],"files":[{"name":name,"sha256":hashlib.sha256((out/name).read_bytes()).hexdigest()} for name in sorted(files)]}
    for name in set(previous_files)-set(files):
        path=out/name
        if path.is_file() or path.is_symlink(): path.unlink()
    write_json(manifest_path,manifest,force)
    return [*files,"exports.json"]


def template(format_name="96",rows=4,columns=6):
    plate={"format":int(format_name),"plate_id":"ASSAY-01"} if format_name in {"96","384"} else {"rows":rows,"columns":columns,"plate_id":"CUSTOM-01"}
    return {"schema_version":1,"name":"Treatment allocation","plate":plate,
            "samples":[{"sample_id":f"{t}-{b:02d}","label":f"{t} specimen {b}","treatment":t,"biological_replicate":f"B{b:02d}","technical_replicates":2} for t in ("Vehicle","Low dose","High dose") for b in range(1,3)],
            "edge_exclusion":0,"reserved":[],"controls":[{"control_id":"BLANK","kind":"blank","wells":["A1"]}],"fixed_samples":[],
            "constraints":{"no_adjacent_biological":True},"weights":{"row":1,"column":1,"adjacent_treatment":.35,"adjacent_biological":1},
            "notes":"Edit this synthetic example to match your experiment. Technical wells are not independent biological replicates."}


def _formats(value):
    result=value.split(",")
    if not result or any(f not in {"csv","svg","pdf"} for f in result): raise argparse.ArgumentTypeError("formats must be a comma-separated subset of csv,svg,pdf")
    return result


def parser():
    p=argparse.ArgumentParser(prog="plate-ledger",description="Seeded constrained plate allocation, independent audit and printable atlas.")
    p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="command",required=True)
    t=sub.add_parser("template",help="Write an editable starting specification")
    t.add_argument("--format",choices=["96","384","custom"],default="96")
    t.add_argument("--rows",type=int,default=4); t.add_argument("--columns",type=int,default=6)
    t.add_argument("--out",required=True); t.add_argument("--force",action="store_true")
    q=sub.add_parser("explain",help="Check necessary feasibility conditions without optimizing")
    q.add_argument("spec"); q.add_argument("--out"); q.add_argument("--force",action="store_true")
    run=sub.add_parser("plan",help="Optimize, freeze, independently validate and export")
    run.add_argument("spec"); run.add_argument("--seed",type=int,default=20261202)
    run.add_argument("--candidates",type=int,default=6); run.add_argument("--iterations",type=int,default=20000)
    run.add_argument("--method",choices=["auto","exact","heuristic"],default="auto")
    run.add_argument("--initializer",choices=["hybrid","csp","random"],default="hybrid",help="Construct a hard-feasible start, force general CSP, or retain the V1 random baseline")
    run.add_argument("--feasibility-nodes",type=int,default=20000,help="Initializer decision alternatives per candidate; 0 disables constructive search")
    run.add_argument("--feasibility-work",type=int,default=5000000,help="Initializer propagation/graph operation limit per candidate")
    run.add_argument("--out",required=True); run.add_argument("--formats",type=_formats,default=["csv","svg","pdf"])
    run.add_argument("--csv-order",choices=["row","column"],default="row"); run.add_argument("--force",action="store_true")
    run.add_argument("--failure-report",help="Save structured infeasibility or bounded-search failure evidence")
    v=sub.add_parser("validate",help="Reopen and independently verify frozen plan and optional CSV")
    v.add_argument("plan"); v.add_argument("--csv"); v.add_argument("--out"); v.add_argument("--force",action="store_true")
    e=sub.add_parser("export",help="Reopen frozen plan and regenerate a bundle")
    e.add_argument("plan"); e.add_argument("--out",required=True); e.add_argument("--formats",type=_formats,default=["csv","svg","pdf"])
    e.add_argument("--csv-order",choices=["row","column"],default="row"); e.add_argument("--force",action="store_true")
    c=sub.add_parser("compare",help="Compare candidates from verified plans")
    c.add_argument("plans",nargs="+"); c.add_argument("--out",required=True); c.add_argument("--force",action="store_true")
    s=sub.add_parser("select",help="Freeze another recorded feasible candidate with an explicit reason")
    s.add_argument("plan"); s.add_argument("--candidate",type=int,required=True); s.add_argument("--reason",required=True)
    s.add_argument("--out",required=True); s.add_argument("--force",action="store_true")
    return p


def main(argv=None):
    args=parser().parse_args(argv)
    try:
        if args.command=="template":
            write_json(args.out,normalize_spec(template(args.format,args.rows,args.columns)),args.force)
            print(f"Wrote editable specification: {args.out}")
        elif args.command=="explain":
            report=explain(read_spec(args.spec))
            if args.out: write_json(args.out,report,args.force)
            print(json.dumps(report,ensure_ascii=False,indent=2)); return 2 if report["status"]=="proven_infeasible" else 0
        elif args.command=="plan":
            spec=read_spec(args.spec); result=solve(spec,args.seed,args.candidates,args.iterations,args.method,args.initializer,args.feasibility_nodes,args.feasibility_work); plan=freeze(spec,result)
            files=export_bundle(plan,args.out,args.formats,args.csv_order,args.force); m=result["metrics"]
            print(f"FROZEN {plan['plan_sha256']}\n{len(files)} files written to {args.out}\n{m['technical_units']} sample units; objective {m['objective']:.6f}; hard constraints satisfied.\nMethod: {result['method']}; optimality: {result['optimality']}.\nIndependent verifier: passed; reopen with validate.")
        elif args.command=="validate":
            report=verify_plan(read_json(args.plan),args.csv)
            if args.out: write_json(args.out,report,args.force)
            print(json.dumps(report,ensure_ascii=False,indent=2)); return 0 if report["valid"] else 3
        elif args.command=="export":
            plan=checked_plan(args.plan); files=export_bundle(plan,args.out,args.formats,args.csv_order,args.force)
            print(f"Reopened frozen plan {plan['plan_sha256']}; regenerated {len(files)} files in {args.out}.")
        elif args.command=="compare":
            plans=[(str(Path(path)),checked_plan(path)) for path in args.plans]
            atomic_write(args.out,comparison_csv(plans),args.force)
            same=len({plan["spec_sha256"] for _,plan in plans})==1
            print(f"Compared {len(plans)} plans in {args.out}. "+("Same specification: objectives are comparable." if same else "Specifications differ: objective/weights/capacity may not be comparable; inspect spec_sha256."))
        elif args.command=="select":
            parent=checked_plan(args.plan); matches=[c for c in parent["result"]["candidates"] if c["candidate"]==args.candidate and c["feasible"]]
            if not matches: raise DesignError(f"Candidate {args.candidate} is not a recorded feasible candidate.")
            if not args.reason.strip() or len(args.reason)>1000: raise DesignError("Manual selection requires a reason of 1 to 1000 characters.")
            result=copy.deepcopy(parent["result"]); chosen=matches[0]
            result.update(layout=chosen["layout"],metrics=chosen["metrics"],selected_candidate=args.candidate,selection_policy="manual_candidate",selection_reason=args.reason,parent_plan_sha256=parent["plan_sha256"],optimality="recorded_feasible_candidate_not_proven")
            plan=freeze(parent["spec"],result); export_bundle(plan,args.out,force=args.force)
            print(f"Frozen candidate {args.candidate}; recorded reason and parent hash. Output: {args.out}")
        return 0
    except (DesignError,OSError,RuntimeError,UnicodeError) as exc:
        code=exc.code if isinstance(exc,DesignError) else "runtime_error"
        report={"status":code,"message":str(exc),"details":getattr(exc,"details",[])}
        failure_path=getattr(args,"failure_report",None)
        if failure_path:
            try: write_json(failure_path,report,getattr(args,"force",False))
            except (DesignError,OSError) as save_error: print(f"Could not save failure report: {save_error}",file=sys.stderr)
        print(json.dumps(report,ensure_ascii=False,indent=2),file=sys.stderr)
        return 3 if code=="invalid_plan" else 2

"""Strict JSON/CSV input, portable frozen plans and atomic output files."""
from __future__ import annotations
import csv
import io
import json
import os
from pathlib import Path
import platform
import tempfile
from . import __version__
from .core import DesignError, Problem, digest, expand_units, normalize_spec, row_name, well_name

CSV_FIELDS=["plate_id","well","row","column","row_major_index_0","column_major_index_0","status","unit_id","sample_id","label","treatment","biological_replicate","technical_replicate","control_id","control_kind"]


def _unique_pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise DesignError(f"Duplicate JSON key {k!r}; ambiguous documents are rejected.")
        result[k]=v
    return result


def read_json(path):
    p=Path(path)
    if p.stat().st_size>16*1024*1024: raise DesignError("JSON input exceeds the 16 MiB limit.")
    def reject_constant(value): raise DesignError(f"Nonfinite JSON constant {value} is not allowed.")
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"),object_pairs_hook=_unique_pairs,parse_constant=reject_constant)
    except json.JSONDecodeError as exc:
        raise DesignError(f"Invalid JSON in {p}: line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc


def read_spec(path):
    raw=read_json(path)
    if not isinstance(raw,dict): raise DesignError("Specification must be a JSON object.")
    if "samples_csv" in raw:
        if "samples" in raw: raise DesignError("Use samples or samples_csv, not both.")
        filename=raw.pop("samples_csv")
        if not isinstance(filename,str) or not filename: raise DesignError("samples_csv must name a CSV file relative to this specification.")
        with (Path(path).parent/filename).open(encoding="utf-8-sig",newline="") as f:
            reader=csv.DictReader(f); fields=reader.fieldnames or []
            required={"sample_id","treatment","biological_replicate","technical_replicates"}
            if len(fields)!=len(set(fields)) or not required<=set(fields):
                raise DesignError("Sample CSV needs unique headers: sample_id,treatment,biological_replicate,technical_replicates (optional label and metadata columns).")
            raw["samples"]=[]
            for line,row in enumerate(reader,2):
                if None in row or any(v is None for v in row.values()): raise DesignError(f"Sample CSV line {line}: inconsistent field count.")
                try: reps=int(row["technical_replicates"])
                except ValueError as exc: raise DesignError(f"Sample CSV line {line}: technical_replicates must be an integer.") from exc
                sample={k:row[k] for k in ("sample_id","treatment","biological_replicate")}
                sample["technical_replicates"]=reps
                if "label" in row: sample["label"]=row["label"]
                sample["metadata"]={k:v for k,v in row.items() if k not in required|{"label"}}
                raw["samples"].append(sample)
    return normalize_spec(raw)


def atomic_write(path,data,overwrite=False):
    target=Path(path); target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists() and not overwrite: raise DesignError(f"Output already exists: {target}. Choose another path or use --force.","output_exists")
    fd,temporary=tempfile.mkstemp(prefix=f".{target.name}.",dir=target.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data.encode("utf-8") if isinstance(data,str) else data); f.flush(); os.fsync(f.fileno())
        if overwrite: os.replace(temporary,target)
        else: os.link(temporary,target); os.unlink(temporary)
    except FileExistsError as exc:
        raise DesignError(f"Output appeared while writing: {target}; not overwritten.","output_exists") from exc
    finally:
        if os.path.exists(temporary): os.unlink(temporary)


def write_json(path,value,overwrite=False):
    atomic_write(path,json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n",overwrite)


def freeze(spec,result):
    spec=normalize_spec(spec); result.setdefault("selection_policy","minimum_objective")
    claim="Best objective among the recorded feasible candidates." if result["selection_policy"]=="minimum_objective" else "Explicit recorded feasible candidate selected; see selection_reason."
    body={"schema_version":1,"document_type":"plate-ledger-frozen-plan",
          "software":{"name":"Plate Ledger","version":__version__,"solver_version":result.get("solver_version","exact-enumeration-1" if result["method"]=="exact" else "annealed-swaps-1"),"python_version":platform.python_version(),"python_implementation":platform.python_implementation()},
          "spec":spec,"spec_sha256":digest(spec),"units":expand_units(spec),"result":result,
          "audit_policy":{"ordering":"row-major; A1 is top left",
                          "rng":"Python random.Random MT19937; candidate seed = first 64 SHA256 bits of plate-ledger-v1:<seed>:<candidate>",
                          "claim":claim+" Constrained optimization is not uniform random sampling.",
                          "hash_scope":"canonical JSON body excluding plan_sha256; integrity check, not a signature"}}
    if result.get("initialization_schema_version")==1:
        body["audit_policy"]["initializer_rng"]="Separate random.Random; first 64 SHA256 bits of plate-ledger-initializer-2:<candidate_seed>. Node/work budgets separate from soft swaps."
    body["plan_sha256"]=digest(body)
    return body


def records(plan):
    spec,layout=plan["spec"],plan["result"]["layout"]; p=Problem(spec); output=[]
    for i in range(p.size):
        r,c=divmod(i,p.cols); row={k:"" for k in CSV_FIELDS}
        row.update(plate_id=spec["plate"]["plate_id"],well=well_name(i,p.cols),row=row_name(r),column=str(c+1),row_major_index_0=str(i),column_major_index_0=str(c*p.rows+r))
        u=layout[i]
        if u>=0:
            row.update(status="sample",**{k:str(p.units[u][k]) for k in ("unit_id","sample_id","label","treatment","biological_replicate","technical_replicate")})
        elif i in p.controls:
            control=p.controls[i]; row.update(status="control",control_id=control["control_id"],label=control["label"],control_kind=control["kind"])
        elif i in p.reserved: row["status"]="reserved"
        elif i in p.excluded: row["status"]="excluded_edge"
        else: row["status"]="unused"
        output.append(row)
    return output


def csv_text(plan,order="row"):
    rows=records(plan)
    if order=="column": rows.sort(key=lambda r:int(r["column_major_index_0"]))
    stream=io.StringIO(newline=""); writer=csv.DictWriter(stream,fieldnames=CSV_FIELDS,lineterminator="\n")
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue()


def comparison_csv(plans):
    stream=io.StringIO(newline=""); writer=csv.writer(stream,lineterminator="\n")
    writer.writerow(["plan","plan_sha256","spec_sha256","candidate","candidate_seed","feasible","initial_objective","initial_hard_violations","initializer","initialization_status","initialization_nodes","initialization_work","initialization_work_model","initialization_backtracks","initialization_prunes","objective","row_loss","column_loss","adjacent_treatment_pairs","adjacent_biological_pairs","row_cramers_v","column_cramers_v"])
    for name,plan in plans:
        for c in plan["result"]["candidates"]:
            m=c.get("metrics") or {}; init=c.get("initialization",{})
            writer.writerow([name,plan["plan_sha256"],plan["spec_sha256"],c["candidate"],c["seed"],c["feasible"],c.get("initial_objective"),c.get("initial_hard_violations"),init.get("method",""),init.get("status",""),init.get("nodes",""),init.get("work",""),init.get("work_model","domain-scan-v1" if init else ""),init.get("backtracks",""),init.get("prunes",""),m.get("objective",""),m.get("row_loss",""),m.get("column_loss",""),m.get("adjacent_treatment_pairs",""),m.get("adjacent_biological_pairs",""),m.get("row_association",{}).get("cramers_v",""),m.get("column_association",{}).get("cramers_v","")])
    return stream.getvalue()

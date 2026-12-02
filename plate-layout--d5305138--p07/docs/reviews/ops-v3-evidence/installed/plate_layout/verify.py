"""Independent saved-plan verifier: standard library only; no solver imports.

Rebuild identities, geometry, all constraints, scores and CSV fields directly.
This intentionally uses straightforward loops instead of the incremental solver.
"""
from __future__ import annotations
from collections import Counter
import csv
import hashlib
import json
import math


def _hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def _row(r):
    result=""; r+=1
    while r:
        r,digit=divmod(r-1,26); result=chr(65+digit)+result
    return result


def _statistics(table):
    n=sum(map(sum,table)); row_n=list(map(sum,table))
    col_n=[sum(row[j] for row in table) for j in range(len(table[0]))] if table else []
    chi2=0.0
    for i in range(len(table)):
        for j in range(len(col_n)):
            e=row_n[i]*col_n[j]/n if n else 0
            if e>0: chi2+=(table[i][j]-e)**2/e
    g,levels=sum(x>0 for x in row_n),sum(x>0 for x in col_n)
    return {"chi_square":chi2,"degrees_of_freedom":max(0,g-1)*max(0,levels-1),
            "cramers_v":(chi2/(n*min(g-1,levels-1)))**.5 if min(g,levels)>1 else None,
            "defined":min(g,levels)>1,"sample_count":n,"occupied_levels":levels,"table":table,"axis_totals":col_n}


def _near(a,b):
    if a is None or b is None: return a is b
    if isinstance(a,bool) or isinstance(b,bool): return type(a) is type(b) and a==b
    if isinstance(a,(float,int)) and isinstance(b,(float,int)):
        return math.isfinite(a) and math.isfinite(b) and math.isclose(a,b,abs_tol=1e-9,rel_tol=1e-9)
    if isinstance(a,list) and isinstance(b,list): return len(a)==len(b) and all(_near(x,y) for x,y in zip(a,b))
    return a==b


def verify_plan(plan,csv_path=None):
    errors,checks=[],[]
    try:
        if not isinstance(plan,dict) or plan.get("document_type")!="plate-ledger-frozen-plan" or plan.get("schema_version")!=1:
            return {"valid":False,"errors":["Unsupported frozen-plan document type or schema."],"checks":[]}
        if _hash({k:v for k,v in plan.items() if k!="plan_sha256"})!=plan.get("plan_sha256"):
            errors.append("Plan SHA-256 mismatch: document changed after freezing.")
        spec=plan["spec"]
        if _hash(spec)!=plan.get("spec_sha256"): errors.append("Embedded specification SHA-256 mismatch.")
        checks.append("canonical document and specification digests")
        rows,cols=spec["plate"]["rows"],spec["plate"]["columns"]
        if type(rows) is not int or type(cols) is not int or not (1<=rows<=32 and 1<=cols<=48): raise ValueError("Invalid plate dimensions.")
        names=[_row(r)+str(c+1) for r in range(rows) for c in range(cols)]; idx={n:i for i,n in enumerate(names)}
        edge=spec["edge_exclusion"]
        if type(edge) is not int or not 0<=edge<=min(rows,cols): raise ValueError("Invalid edge_exclusion.")
        reserved=set(spec["reserved"])
        if len(reserved)!=len(spec["reserved"]) or not reserved<=idx.keys(): raise ValueError("Invalid or duplicated reserved well.")
        control_map,control_ids={},set()
        for c in spec["controls"]:
            if c["control_id"] in control_ids or c["kind"] not in {"blank","positive","negative","reference"} or not c["wells"]: raise ValueError("Invalid control declaration.")
            control_ids.add(c["control_id"])
            for well in c["wells"]:
                if well not in idx or well in reserved or well in control_map: raise ValueError("Invalid or overlapping control well.")
                control_map[well]=c
        excluded={names[r*cols+c] for r in range(rows) for c in range(cols) if min(r,rows-1-r,c,cols-1-c)<edge}
        eligible=set(names)-reserved-control_map.keys()-excluded
        units,sample_ids=[],set()
        for s in spec["samples"]:
            if s["sample_id"] in sample_ids: raise ValueError("Duplicate sample identity in frozen specification.")
            sample_ids.add(s["sample_id"])
            for key in ("sample_id","label","treatment","biological_replicate"):
                if not isinstance(s[key],str) or not s[key].strip(): raise ValueError(f"Invalid sample {key}.")
            reps=s["technical_replicates"]
            if type(reps) is not int or not 1<=reps<=1536: raise ValueError("Invalid technical replicate count.")
            for rep in range(1,reps+1):
                units.append({"unit_id":f"U{len(units)+1:04d}","sample_id":s["sample_id"],"label":s["label"],"treatment":s["treatment"],"biological_replicate":s["biological_replicate"],"technical_replicate":rep})
        if units!=plan["units"]: errors.append("Expanded unit table does not match embedded sample identities and replicate counts.")
        n=len(units); fixed,fixed_units={},set()
        unit_keys={(u["sample_id"],u["technical_replicate"]):i for i,u in enumerate(units)}
        for f in spec["fixed_samples"]:
            u=unit_keys[(f["sample_id"],f["technical_replicate"])]
            if f["well"] not in eligible or f["well"] in fixed or u in fixed_units: raise ValueError("Invalid fixed sample declaration.")
            fixed[f["well"]]=u; fixed_units.add(u)
        constraints=spec["constraints"]
        for key in ("no_adjacent_treatment","no_adjacent_biological"):
            if type(constraints[key]) is not bool: raise ValueError("Invalid hard constraint boolean.")
        for key in ("max_treatment_per_row","max_treatment_per_column","max_biological_per_row","max_biological_per_column"):
            cap=constraints[key]
            if cap is not None and (type(cap) is not int or cap<1): raise ValueError("Invalid hard cap.")
        weights=spec["weights"]
        for key in ("row","column","adjacent_treatment","adjacent_biological"):
            if type(weights[key]) not in (int,float) or not math.isfinite(weights[key]) or not 0<=weights[key]<=1000: raise ValueError("Invalid objective weight.")
        checks.append("independent identities, geometry, controls, reservations and constraints")
        treatments=sorted({u["treatment"] for u in units}); bios={(u["treatment"],u["biological_replicate"]) for u in units}
        row_caps=[sum(w in eligible for w in names[r*cols:(r+1)*cols]) for r in range(rows)]
        col_caps=[sum(names[r*cols+c] in eligible for r in range(rows)) for c in range(cols)]
        totals=Counter(u["treatment"] for u in units)
        rt=[[totals[g]*cap/max(1,len(eligible)) for cap in row_caps] for g in treatments]
        ct=[[totals[g]*cap/max(1,len(eligible)) for cap in col_caps] for g in treatments]

        def evaluate(layout,context,require_hard=True):
            if not isinstance(layout,list) or len(layout)!=len(names) or any(type(u) is not int or u< -1 or u>=n for u in layout): raise ValueError(f"{context}: invalid layout length or unit index.")
            if sorted(u for u in layout if u>=0)!=list(range(n)): errors.append(f"{context}: lost or duplicated sample units.")
            for i,u in enumerate(layout):
                if u>=0 and names[i] not in eligible: errors.append(f"{context}: sample in unavailable well {names[i]}.")
            for well,u in fixed.items():
                if layout[idx[well]]!=u: errors.append(f"{context}: fixed unit moved from {well}.")
            row_table,col_table=[],[]
            for g in treatments:
                row_table.append([sum(layout[r*cols+c]>=0 and units[layout[r*cols+c]]["treatment"]==g for c in range(cols)) for r in range(rows)])
                col_table.append([sum(layout[r*cols+c]>=0 and units[layout[r*cols+c]]["treatment"]==g for r in range(rows)) for c in range(cols)])
            row_loss=sum((count-target)**2 for line,targets in zip(row_table,rt) for count,target in zip(line,targets))/max(1,n)
            col_loss=sum((count-target)**2 for line,targets in zip(col_table,ct) for count,target in zip(line,targets))/max(1,n)
            te=be=0
            for r in range(rows):
                for c in range(cols):
                    i=r*cols+c
                    for rr,cc in ((r+1,c),(r,c+1)):
                        if rr>=rows or cc>=cols: continue
                        j=rr*cols+cc
                        if names[i] not in eligible or names[j] not in eligible or layout[i]<0 or layout[j]<0: continue
                        a,b=units[layout[i]],units[layout[j]]
                        same_t=a["treatment"]==b["treatment"]
                        same_b=same_t and a["biological_replicate"]==b["biological_replicate"]
                        te+=same_t; be+=same_b
            hard=int(constraints["no_adjacent_treatment"])*te+int(constraints["no_adjacent_biological"])*be
            if require_hard and constraints["no_adjacent_treatment"] and te: errors.append(f"{context}: {te} forbidden same-treatment adjacent pairs.")
            if require_hard and constraints["no_adjacent_biological"] and be: errors.append(f"{context}: {be} forbidden same-biological-unit adjacent pairs.")
            for grouping in ("treatment","biological"):
                for axis in ("row","column"):
                    key=f"max_{grouping}_per_{axis}"; cap=constraints[key]
                    if cap is None: continue
                    counts=Counter()
                    for i,u in enumerate(layout):
                        if u>=0:
                            group=units[u]["treatment"] if grouping=="treatment" else (units[u]["treatment"],units[u]["biological_replicate"])
                            counts[(group,i//cols if axis=="row" else i%cols)]+=1
                    hard+=sum(max(0,count-cap) for count in counts.values())
                    if require_hard and any(count>cap for count in counts.values()): errors.append(f"{context}: {key} exceeded.")
            computed={"objective":weights["row"]*row_loss+weights["column"]*col_loss+(weights["adjacent_treatment"]*te+weights["adjacent_biological"]*be)/max(1,n),
                    "row_loss":row_loss,"column_loss":col_loss,"adjacent_treatment_pairs":te,"adjacent_biological_pairs":be,
                    "technical_units":n,"biological_units":len(bios),"eligible_wells":len(eligible),"unused_eligible_wells":len(eligible)-n,
                    "treatments":treatments,"row_capacity":row_caps,"column_capacity":col_caps,"row_targets":rt,"column_targets":ct,
                    "row_association":_statistics(row_table),"column_association":_statistics(col_table)}
            if not require_hard: computed["initial_hard_violations"]=hard
            return computed

        def compare_metrics(computed,saved,context):
            if not isinstance(saved,dict): errors.append(f"{context}: missing metrics."); return
            for key,expected in computed.items():
                if key in {"row_association","column_association"}:
                    for subkey,value in expected.items():
                        if not _near(value,saved.get(key,{}).get(subkey)): errors.append(f"{context}: metric {key}.{subkey} mismatch.")
                elif not _near(expected,saved.get(key)): errors.append(f"{context}: metric {key} mismatch.")
            if saved.get("hard_violations")!=[]: errors.append(f"{context}: saved hard violations must be empty.")

        result=plan["result"]; metrics=evaluate(result["layout"],"selected")
        initialization_schema=result.get("initialization_schema_version")
        if initialization_schema not in (None,1) or (initialization_schema is not None and type(initialization_schema) is not int): raise ValueError("Unsupported initialization audit schema.")
        if result.get("solver_version")=="structured-swaps-3" and initialization_schema!=1: raise ValueError("Structured solver requires its initialization audit.")
        if result.get("solver_version") is not None and result["solver_version"]!=plan["software"]["solver_version"]: errors.append("Software and result solver versions differ.")
        if initialization_schema==1:
            settings=result["settings"]
            if settings.get("initializer") not in {"hybrid","csp","random"}: raise ValueError("Invalid initializer setting.")
            for key in ("feasibility_nodes","feasibility_work"):
                if type(settings.get(key)) is not int or settings[key]<0: raise ValueError("Invalid initialization budget.")
        compare_metrics(metrics,result["metrics"],"selected")
        checks.extend(["every expanded unit exactly once, fixed positions and every hard constraint","independent allocation losses, contingency statistics and adjacency counts"])
        candidate_ids,feasible_scores=set(),[]; selected=None
        for candidate in result["candidates"]:
            cid=candidate["candidate"]
            if type(cid) is not int or cid<0 or cid in candidate_ids: raise ValueError("Candidate IDs must be unique nonnegative integers.")
            candidate_ids.add(cid)
            seed=int(hashlib.sha256(f"plate-ledger-v1:{result['seed']}:{cid}".encode()).hexdigest()[:16],16)
            if candidate["seed"]!=seed: errors.append(f"Candidate {cid}: seed derivation mismatch.")
            if type(candidate["feasible"]) is not bool: raise ValueError("Candidate feasibility must be boolean.")
            if initialization_schema==1:
                init=candidate["initialization"]
                if type(init.get("schema_version")) is not int or init["schema_version"]!=1 or init.get("status") not in {"feasible","unknown","not_requested"}: raise ValueError("Invalid initialization result.")
                if init.get("method") not in {"bipartite_components","counted_csp","unconstrained_shuffle","random"}: raise ValueError("Unknown initialization method.")
                if (settings["initializer"]=="random")!=(init["status"]=="not_requested") or (init["method"]=="random")!=(init["status"]=="not_requested"): errors.append(f"Candidate {cid}: initializer setting/status mismatch.")
                if settings["initializer"]=="csp" and init["method"] not in {"counted_csp","unconstrained_shuffle"}: errors.append(f"Candidate {cid}: forced CSP method mismatch.")
                for field in ("node_limit","work_limit","nodes","work","backtracks","prunes"):
                    if type(init.get(field)) is not int or init[field]<0: raise ValueError("Invalid initialization accounting.")
                if init["node_limit"]!=settings["feasibility_nodes"] or init["work_limit"]!=settings["feasibility_work"]: errors.append(f"Candidate {cid}: initializer budget mismatch.")
                if init["nodes"]>init["node_limit"] or init["work"]>init["work_limit"]: errors.append(f"Candidate {cid}: initializer exceeded recorded budget.")
                if result.get("solver_version")=="structured-swaps-3" and init.get("work_model")!="support-bitsets-v2": errors.append(f"Candidate {cid}: missing versioned propagation work model.")
                if "work_model" in init:
                    if init["work_model"] not in {"support-bitsets-v2","not_requested"}: raise ValueError("Unknown propagation work model.")
                    if (init["work_model"]=="not_requested")!=(init["status"]=="not_requested"): errors.append(f"Candidate {cid}: work model/status mismatch.")
                    breakdown=init.get("work_breakdown")
                    if not isinstance(breakdown,dict) or any(type(n) is not int or n<0 for n in breakdown.values()): raise ValueError("Invalid propagation work breakdown.")
                    if sum(breakdown.values())!=init["work"]: errors.append(f"Candidate {cid}: propagation work breakdown does not sum to total.")
                start=evaluate(candidate["initial_layout"],f"candidate {cid} initial",False)
                if not _near(start["objective"],candidate["initial_objective"]) or not _near(start["initial_hard_violations"],candidate["initial_hard_violations"]): errors.append(f"Candidate {cid}: initial objective or hard count mismatch.")
                if init["status"]=="feasible" and start["initial_hard_violations"]!=0: errors.append(f"Candidate {cid}: claimed initialization witness violates hard constraints.")
                if start["initial_hard_violations"]==0 and (not candidate["feasible"] or candidate["objective"]>start["objective"]+1e-9): errors.append(f"Candidate {cid}: feasible initial incumbent was lost or worsened.")
            if candidate["feasible"]:
                cm=evaluate(candidate["layout"],f"candidate {cid}"); compare_metrics(cm,candidate["metrics"],f"candidate {cid}")
                if not _near(cm["objective"],candidate["objective"]): errors.append(f"Candidate {cid}: objective mismatch.")
                feasible_scores.append(cm["objective"])
            elif candidate["layout"] is not None or candidate["metrics"] is not None: errors.append(f"Candidate {cid}: infeasible candidate carries a usable layout.")
            if cid==result["selected_candidate"]: selected=candidate
        if selected is None or not selected["feasible"] or selected["layout"]!=result["layout"]: errors.append("Selected layout does not match selected feasible candidate.")
        policy=result.get("selection_policy")
        if policy not in {"minimum_objective","manual_candidate"}: errors.append("Unknown candidate selection policy.")
        if policy=="manual_candidate" and not result.get("selection_reason"): errors.append("Manual selection must preserve a reason.")
        if policy=="minimum_objective" and feasible_scores and metrics["objective"]>min(feasible_scores)+1e-9: errors.append("Selected candidate is not the best recorded objective.")
        checks.append("all feasible candidates and deterministic candidate seed derivation")
        if initialization_schema==1: checks.append("independent initial witnesses, initial scores/hard counts, retained incumbents and versioned initialization budget consistency; search path not re-executed")
        if csv_path is not None:
            expected_rows={}
            for i,well in enumerate(names):
                r,c=divmod(i,cols)
                record={"plate_id":spec["plate"]["plate_id"],"well":well,"row":_row(r),"column":str(c+1),"row_major_index_0":str(i),"column_major_index_0":str(c*rows+r),
                        "status":"unused","unit_id":"","sample_id":"","label":"","treatment":"","biological_replicate":"","technical_replicate":"","control_id":"","control_kind":""}
                u=result["layout"][i]
                if u>=0:
                    record["status"]="sample"
                    for key,value in units[u].items(): record[key]=str(value)
                elif well in control_map:
                    ctrl=control_map[well]; record.update(status="control",control_id=ctrl["control_id"],control_kind=ctrl["kind"],label=ctrl["label"])
                elif well in reserved: record["status"]="reserved"
                elif well in excluded: record["status"]="excluded_edge"
                expected_rows[well]=record
            with open(csv_path,encoding="utf-8-sig",newline="") as stream:
                reader=csv.DictReader(stream); expected_fields=set(next(iter(expected_rows.values())))
                if len(reader.fieldnames or [])!=len(expected_fields) or set(reader.fieldnames or [])!=expected_fields: errors.append("CSV headers do not match plate-map schema.")
                seen=set()
                for line,row in enumerate(reader,2):
                    well=row.get("well")
                    if well in seen or well not in expected_rows: errors.append(f"CSV line {line}: duplicated or unknown well {well!r}.")
                    elif row!=expected_rows[well]: errors.append(f"CSV line {line}: content differs from frozen plan at {well}.")
                    seen.add(well)
                if seen!=set(names): errors.append("CSV does not contain every plate well exactly once.")
            checks.append("CSV full-well coverage, identities, statuses and both coordinate indices")
        return {"valid":not errors,"errors":errors,"checks":checks,"recomputed_metrics":metrics,"plan_sha256":plan.get("plan_sha256"),"spec_sha256":plan.get("spec_sha256")}
    except (KeyError,TypeError,ValueError,IndexError,OverflowError) as exc:
        errors.append(f"Malformed frozen document: {type(exc).__name__}: {exc}")
        return {"valid":False,"errors":errors,"checks":checks}

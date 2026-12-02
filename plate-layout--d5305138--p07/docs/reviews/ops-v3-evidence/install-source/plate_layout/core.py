"""Strict specification semantics and explicit bounded optimization.

The saved-plan verifier does not import this module. Allocation loss uses eligible
capacity; descriptive association statistics instead use occupied sample margins.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import itertools
import json
import math
import random
import re


class DesignError(ValueError):
    def __init__(self, message, code="invalid_spec", details=None):
        super().__init__(message)
        self.code, self.details = code, details or []


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise DesignError(f"{name} must be an integer in [{low}, {high}]; got {value!r}.")
    return value


def label(value, name, maximum=160):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise DesignError(f"{name} must be a nonempty string of at most {maximum} characters.")
    if value != value.strip() or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise DesignError(f"{name} cannot contain control characters or surrounding whitespace.")
    return value


def keys(obj, allowed, name):
    if not isinstance(obj, dict):
        raise DesignError(f"{name} must be an object.")
    unknown = sorted(set(obj) - set(allowed))
    if unknown:
        raise DesignError(f"Unknown {name} field(s): {', '.join(unknown)}. Fields are never silently ignored.")


def row_name(row):
    text = ""
    row += 1
    while row:
        row, digit = divmod(row - 1, 26)
        text = chr(65 + digit) + text
    return text


def well_name(index, columns):
    return f"{row_name(index // columns)}{index % columns + 1}"


def well_index(name, rows, columns):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Z]+[1-9][0-9]*", name):
        raise DesignError(f"Invalid well {name!r}; use canonical coordinates such as A1 (no leading zero).")
    letters, digits = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", name).groups()
    r = 0
    for ch in letters:
        r = 26 * r + ord(ch) - 64
    c = int(digits)
    if not (1 <= r <= rows and 1 <= c <= columns):
        raise DesignError(f"Well {name} is outside the {rows} × {columns} plate.")
    return (r - 1) * columns + c - 1


def normalize_spec(raw):
    keys(raw, {"schema_version", "name", "plate", "samples", "reserved", "edge_exclusion", "controls", "fixed_samples", "constraints", "weights", "notes"}, "spec")
    if raw.get("schema_version", 1) != 1 or type(raw.get("schema_version", 1)) is not int:
        raise DesignError("Only specification schema_version 1 is supported.")
    p = raw.get("plate", {})
    keys(p, {"format", "rows", "columns", "plate_id"}, "plate")
    standard = {"96": (8, 12), "384": (16, 24)}
    if "format" in p:
        if str(p["format"]) not in standard:
            raise DesignError("plate.format must be 96 or 384; use rows and columns for a custom plate.")
        rows, cols = standard[str(p["format"])]
        if ("rows" in p and p["rows"] != rows) or ("columns" in p and p["columns"] != cols):
            raise DesignError("plate.format conflicts with rows or columns.")
    else:
        rows, cols = p.get("rows"), p.get("columns")
    rows, cols = integer(rows, "plate.rows", 1, 32), integer(cols, "plate.columns", 1, 48)
    edge = integer(raw.get("edge_exclusion", 0), "edge_exclusion", 0, min(rows, cols))
    reserved = raw.get("reserved", [])
    if not isinstance(reserved, list):
        raise DesignError("reserved must be a list of well names.")
    reserve_positions = [well_index(w, rows, cols) for w in reserved]
    if len(reserve_positions) != len(set(reserve_positions)):
        raise DesignError("reserved contains a duplicate well.")
    reserved = [well_name(w, cols) for w in sorted(reserve_positions)]
    sample_list = raw.get("samples", [])
    if not isinstance(sample_list, list):
        raise DesignError("samples must be an array of sample records.")
    samples, sample_ids = [], set()
    for i, s in enumerate(sample_list):
        prefix = f"samples[{i}]"
        keys(s, {"sample_id", "label", "treatment", "biological_replicate", "technical_replicates", "metadata"}, prefix)
        sid = label(s.get("sample_id"), f"{prefix}.sample_id")
        if sid in sample_ids:
            raise DesignError(f"Duplicate sample_id {sid!r}; display labels may repeat, IDs must be unique.")
        sample_ids.add(sid)
        treatment = label(s.get("treatment"), f"{prefix}.treatment")
        bio = label(s.get("biological_replicate"), f"{prefix}.biological_replicate")
        reps = integer(s.get("technical_replicates", 1), f"{prefix}.technical_replicates", 1, 1536)
        metadata = s.get("metadata", {})
        if not isinstance(metadata, dict) or any(not isinstance(k, str) for k in metadata):
            raise DesignError(f"{prefix}.metadata must be an object.")
        try:
            canonical(metadata)
        except (TypeError, ValueError) as exc:
            raise DesignError(f"{prefix}.metadata must contain finite JSON values: {exc}") from exc
        samples.append({"sample_id": sid, "label": label(s.get("label", sid), f"{prefix}.label"), "treatment": treatment,
                        "biological_replicate": bio, "technical_replicates": reps, "metadata": metadata})
    total_units = sum(s["technical_replicates"] for s in samples)
    if total_units > rows * cols:
        message = f"Capacity proof: {total_units} sample units exceed physical plate capacity {rows * cols}, before controls/exclusions."
        raise DesignError(message, "proven_infeasible", [message])
    controls, control_ids, control_wells = [], set(), set()
    if not isinstance(raw.get("controls", []), list):
        raise DesignError("controls must be a list.")
    for i, c in enumerate(raw.get("controls", [])):
        keys(c, {"control_id", "label", "kind", "wells"}, f"controls[{i}]")
        cid = label(c.get("control_id"), f"controls[{i}].control_id")
        if cid in control_ids:
            raise DesignError(f"Duplicate control_id {cid!r}.")
        control_ids.add(cid)
        kind = c.get("kind", "reference")
        if not isinstance(kind, str) or kind not in {"blank", "positive", "negative", "reference"}:
            raise DesignError(f"Control {cid}: kind must be blank, positive, negative or reference.")
        if not isinstance(c.get("wells"), list) or not c["wells"]:
            raise DesignError(f"Control {cid} needs a nonempty wells list.")
        positions = []
        for w in c["wells"]:
            pos = well_index(w, rows, cols)
            if pos in control_wells or pos in reserve_positions:
                raise DesignError(f"Control {cid} at {w} overlaps another control or reserved well.")
            control_wells.add(pos)
            positions.append(pos)
        controls.append({"control_id": cid, "label": label(c.get("label", cid), f"controls[{i}].label"), "kind": kind,
                         "wells": [well_name(w, cols) for w in sorted(positions)]})
    fixed, fixed_wells, fixed_units = [], set(), set()
    sample_by_id = {s["sample_id"]: s for s in samples}
    if not isinstance(raw.get("fixed_samples", []), list):
        raise DesignError("fixed_samples must be a list.")
    for i, f in enumerate(raw.get("fixed_samples", [])):
        keys(f, {"sample_id", "technical_replicate", "well"}, f"fixed_samples[{i}]")
        sid = label(f.get("sample_id"), f"fixed_samples[{i}].sample_id")
        if sid not in sample_by_id:
            raise DesignError(f"Fixed sample references unknown sample_id {sid!r}.")
        rep = integer(f.get("technical_replicate"), "fixed technical_replicate", 1, sample_by_id[sid]["technical_replicates"])
        pos = well_index(f.get("well"), rows, cols)
        if pos in reserve_positions or pos in control_wells or min(pos // cols, rows - 1 - pos // cols, pos % cols, cols - 1 - pos % cols) < edge:
            raise DesignError(f"Fixed sample {sid} at {f['well']} is not sample-eligible.")
        if pos in fixed_wells or (sid, rep) in fixed_units:
            raise DesignError(f"Fixed sample {sid}: duplicate unit or fixed well {f['well']}.")
        fixed_wells.add(pos); fixed_units.add((sid, rep))
        fixed.append({"sample_id": sid, "technical_replicate": rep, "well": f["well"]})
    constraints = raw.get("constraints", {})
    bools = {"no_adjacent_treatment", "no_adjacent_biological"}
    caps = {"max_biological_per_row", "max_biological_per_column", "max_treatment_per_row", "max_treatment_per_column"}
    keys(constraints, bools | caps, "constraints")
    cons = {}
    for key in sorted(bools):
        value = constraints.get(key, False)
        if type(value) is not bool:
            raise DesignError(f"constraints.{key} must be true or false.")
        cons[key] = value
    for key in sorted(caps):
        value = constraints.get(key)
        cons[key] = integer(value, f"constraints.{key}", 1, 1536) if value is not None else None
    defaults = {"row": 1.0, "column": 1.0, "adjacent_treatment": .35, "adjacent_biological": 1.0}
    weights = raw.get("weights", {})
    keys(weights, defaults, "weights")
    for key in defaults:
        value = weights.get(key, defaults[key])
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1000:
            raise DesignError(f"weights.{key} must be finite and between 0 and 1000.")
        defaults[key] = float(value)
    notes = raw.get("notes", "")
    if not isinstance(notes, str) or len(notes) > 5000:
        raise DesignError("notes must be text of at most 5000 characters.")
    return {"schema_version": 1, "name": label(raw.get("name", "Untitled plate"), "name"),
            "plate": {"rows": rows, "columns": cols, "plate_id": label(p.get("plate_id", "PLATE-01"), "plate_id")},
            "samples": samples, "reserved": reserved, "edge_exclusion": edge, "controls": controls,
            "fixed_samples": fixed, "constraints": cons, "weights": defaults, "notes": notes}


def expand_units(spec):
    units = []
    for s in spec["samples"]:
        for rep in range(1, s["technical_replicates"] + 1):
            units.append({"unit_id": f"U{len(units)+1:04d}", "sample_id": s["sample_id"], "label": s["label"],
                          "treatment": s["treatment"], "biological_replicate": s["biological_replicate"], "technical_replicate": rep})
    return units


@dataclass
class Problem:
    spec: dict
    def __post_init__(self):
        p = self.spec["plate"]
        self.rows, self.cols = p["rows"], p["columns"]
        self.size = self.rows * self.cols
        self.units = expand_units(self.spec); self.n = len(self.units)
        self.treatments = sorted({u["treatment"] for u in self.units})
        self.bios = sorted({(u["treatment"], u["biological_replicate"]) for u in self.units})
        self.t = [self.treatments.index(u["treatment"]) for u in self.units]
        self.b = [self.bios.index((u["treatment"], u["biological_replicate"])) for u in self.units]
        wi = lambda w: well_index(w, self.rows, self.cols)
        self.reserved = {wi(w) for w in self.spec["reserved"]}
        self.controls = {wi(w): c for c in self.spec["controls"] for w in c["wells"]}
        edge = self.spec["edge_exclusion"]
        self.excluded = {i for i in range(self.size) if min(i // self.cols, self.rows - 1 - i // self.cols, i % self.cols, self.cols - 1 - i % self.cols) < edge}
        self.eligible = [i for i in range(self.size) if i not in self.reserved | self.controls.keys() | self.excluded]
        self.eligible_set = set(self.eligible)
        unit_by_key = {(u["sample_id"], u["technical_replicate"]): i for i, u in enumerate(self.units)}
        self.fixed = {wi(f["well"]): unit_by_key[(f["sample_id"], f["technical_replicate"])] for f in self.spec["fixed_samples"]}
        self.movable = [i for i in self.eligible if i not in self.fixed]
        self.free_units = [u for u in range(self.n) if u not in self.fixed.values()]
        self.row_capacity = [sum(i // self.cols == r for i in self.eligible) for r in range(self.rows)]
        self.col_capacity = [sum(i % self.cols == c for i in self.eligible) for c in range(self.cols)]
        self.edges, self.neighbors = [], [[] for _ in range(self.size)]
        for i in self.eligible:
            for j in (i+1, i+self.cols):
                if j in self.eligible_set and (j == i+self.cols or i//self.cols == j//self.cols):
                    self.edges.append((i,j)); self.neighbors[i].append(j); self.neighbors[j].append(i)
        m, totals = max(1,len(self.eligible)), Counter(self.t)
        self.row_targets = [[totals[g]*cap/m for cap in self.row_capacity] for g in range(len(self.treatments))]
        self.col_targets = [[totals[g]*cap/m for cap in self.col_capacity] for g in range(len(self.treatments))]


def association(table):
    row_totals = [sum(row) for row in table]
    col_totals = [sum(row[c] for row in table) for c in range(len(table[0]))] if table else []
    n = sum(row_totals)
    active_rows, active_cols = sum(x>0 for x in row_totals), sum(x>0 for x in col_totals)
    chi2 = 0.0
    if n:
        for r,nr in enumerate(row_totals):
            for c,nc in enumerate(col_totals):
                expected = nr*nc/n
                if expected: chi2 += (table[r][c]-expected)**2/expected
    defined = n>0 and min(active_rows,active_cols)>1
    return {"chi_square":chi2,"degrees_of_freedom":max(0,active_rows-1)*max(0,active_cols-1),
            "cramers_v":math.sqrt(max(0.0,chi2/(n*min(active_rows-1,active_cols-1)))) if defined else None,
            "defined":defined,"sample_count":n,"occupied_levels":active_cols,"table":table,"axis_totals":col_totals,
            "interpretation":"descriptive only; technical units are not independent biological replicates"}


def violation_details(p, layout):
    cons, details = p.spec["constraints"], []
    if len(layout) != p.size: return ["Layout length does not equal plate capacity."]
    if sorted(u for u in layout if u>=0) != list(range(p.n)):
        details.append("Every expanded sample unit must appear exactly once.")
    for i,u in enumerate(layout):
        if u>=0 and i not in p.eligible_set: details.append(f"Sample occupies unavailable well {well_name(i,p.cols)}.")
    for i,u in p.fixed.items():
        if layout[i]!=u: details.append(f"Fixed sample moved from {well_name(i,p.cols)}.")
    if details: return details
    for i,j in p.edges:
        a,b=layout[i],layout[j]
        if a<0 or b<0: continue
        if cons["no_adjacent_treatment"] and p.t[a]==p.t[b]:
            details.append(f"Adjacent treatment at {well_name(i,p.cols)} / {well_name(j,p.cols)}.")
        if cons["no_adjacent_biological"] and p.b[a]==p.b[b]:
            details.append(f"Adjacent biological unit at {well_name(i,p.cols)} / {well_name(j,p.cols)}.")
    for key,codes,axis in [("max_treatment_per_row",p.t,"row"),("max_treatment_per_column",p.t,"column"),
                           ("max_biological_per_row",p.b,"row"),("max_biological_per_column",p.b,"column")]:
        cap=cons[key]
        if cap is None: continue
        counts=Counter((codes[u],i//p.cols if axis=="row" else i%p.cols) for i,u in enumerate(layout) if u>=0)
        for (g,level),count in sorted(counts.items()):
            if count>cap: details.append(f"{key}: group {g+1}, {axis} {level+1} has {count}, limit {cap}.")
    return details


def diagnose(spec, layout):
    p=Problem(spec)
    if len(layout)!=p.size or any(type(u) is not int or u< -1 or u>=p.n for u in layout):
        raise DesignError("Invalid numeric layout; use one valid unit index or -1 per plate well.")
    rt,ct=[[0]*p.rows for _ in p.treatments],[[0]*p.cols for _ in p.treatments]
    for i,u in enumerate(layout):
        if u>=0: rt[p.t[u]][i//p.cols]+=1; ct[p.t[u]][i%p.cols]+=1
    row_loss=sum((rt[g][r]-p.row_targets[g][r])**2 for g in range(len(rt)) for r in range(p.rows))/max(1,p.n)
    col_loss=sum((ct[g][c]-p.col_targets[g][c])**2 for g in range(len(ct)) for c in range(p.cols))/max(1,p.n)
    te=be=0
    for i,j in p.edges:
        a,b=layout[i],layout[j]
        if a>=0 and b>=0: te+=p.t[a]==p.t[b]; be+=p.b[a]==p.b[b]
    w=spec["weights"]
    objective=w["row"]*row_loss+w["column"]*col_loss+(w["adjacent_treatment"]*te+w["adjacent_biological"]*be)/max(1,p.n)
    return {"objective":objective,"row_loss":row_loss,"column_loss":col_loss,
            "adjacent_treatment_pairs":te,"adjacent_biological_pairs":be,"treatments":p.treatments,
            "technical_units":p.n,"biological_units":len(p.bios),"eligible_wells":len(p.eligible),"unused_eligible_wells":len(p.eligible)-p.n,
            "row_capacity":p.row_capacity,"column_capacity":p.col_capacity,"row_targets":p.row_targets,"column_targets":p.col_targets,
            "row_association":association(rt),"column_association":association(ct),"hard_violations":violation_details(p,layout)}


def independent_set_bound(p):
    """Exact alpha for the eligible bipartite grid, via maximum matching/König."""
    matched={}
    def augment(i,seen):
        for j in p.neighbors[i]:
            if j in seen: continue
            seen.add(j)
            if j not in matched or augment(matched[j],seen): matched[j]=i; return True
        return False
    for i in p.eligible:
        if (i//p.cols+i%p.cols)%2==0: augment(i,set())
    return len(p.eligible)-len(matched)


def explain(spec):
    p,proofs=Problem(spec),[]
    if p.n>len(p.eligible): proofs.append(f"Capacity proof: {p.n} sample units require distinct eligible wells; only {len(p.eligible)} remain.")
    cons=spec["constraints"]
    for prefix,codes in [("treatment",p.t),("biological",p.b)]:
        totals=Counter(codes)
        for suffix,capacities in [("row",p.row_capacity),("column",p.col_capacity)]:
            cap=cons[f"max_{prefix}_per_{suffix}"]
            if cap is not None:
                bound=sum(min(x,cap) for x in capacities)
                for g,count in sorted(totals.items()):
                    if count>bound: proofs.append(f"{prefix} group {g+1} has {count} units, but {suffix} cap {cap} allows at most {bound}.")
        if cons[f"no_adjacent_{prefix}"]:
            bound=independent_set_bound(p)
            for g,count in sorted(totals.items()):
                if count>bound: proofs.append(f"Adjacency proof: {prefix} group {g+1} has {count} units; maximum independent set has {bound} wells.")
    for i,a in p.fixed.items():
        for j in p.neighbors[i]:
            if j<=i or j not in p.fixed: continue
            b=p.fixed[j]
            for prefix,codes in [("treatment",p.t),("biological",p.b)]:
                if cons[f"no_adjacent_{prefix}"] and codes[a]==codes[b]: proofs.append(f"Fixed-position proof: {well_name(i,p.cols)} and {well_name(j,p.cols)} violate no_adjacent_{prefix}.")
    for prefix,codes in [("treatment",p.t),("biological",p.b)]:
        for suffix in ("row","column"):
            cap=cons[f"max_{prefix}_per_{suffix}"]
            counts=Counter((codes[u],i//p.cols if suffix=="row" else i%p.cols) for i,u in p.fixed.items())
            if cap is not None and any(n>cap for n in counts.values()): proofs.append(f"Fixed-position proof: fixed units exceed max_{prefix}_per_{suffix}={cap}.")
    return {"status":"proven_infeasible" if proofs else "necessary_checks_passed","proofs":proofs,
            "sample_units":p.n,"biological_units":len(p.bios),"eligible_wells":len(p.eligible),"control_wells":len(p.controls),"reserved_wells":len(p.reserved),
            "sample_edge_exclusion":spec["edge_exclusion"],"row_capacity":p.row_capacity,"column_capacity":p.col_capacity,
            "note":"Passing necessary checks does not prove joint feasibility."}


class SearchState:
    """Incremental cost for swaps; a separate full check precedes export."""
    def __init__(self,p,layout):
        self.p,self.layout=p,list(layout)
        self.rt,self.ct=[[0]*p.rows for _ in p.treatments],[[0]*p.cols for _ in p.treatments]
        self.rb,self.cb=[[0]*p.rows for _ in p.bios],[[0]*p.cols for _ in p.bios]
        for i,u in enumerate(layout):
            if u>=0:
                self.rt[p.t[u]][i//p.cols]+=1; self.ct[p.t[u]][i%p.cols]+=1
                self.rb[p.b[u]][i//p.cols]+=1; self.cb[p.b[u]][i%p.cols]+=1
        self.row_ss=sum((self.rt[g][r]-p.row_targets[g][r])**2 for g in range(len(p.treatments)) for r in range(p.rows))
        self.col_ss=sum((self.ct[g][c]-p.col_targets[g][c])**2 for g in range(len(p.treatments)) for c in range(p.cols))
        self.te=self.be=0
        for i,j in p.edges:
            te,be=self.edge(i,j); self.te+=te; self.be+=be
        self.cap=0
        for key,arr in [("max_treatment_per_row",self.rt),("max_treatment_per_column",self.ct),("max_biological_per_row",self.rb),("max_biological_per_column",self.cb)]:
            cap=p.spec["constraints"][key]
            if cap is not None: self.cap+=sum(max(0,x-cap) for row in arr for x in row)
    def edge(self,i,j):
        a,b=self.layout[i],self.layout[j]
        if a<0 or b<0: return 0,0
        return int(self.p.t[a]==self.p.t[b]),int(self.p.b[a]==self.p.b[b])
    def hard(self):
        c=self.p.spec["constraints"]
        return self.cap+int(c["no_adjacent_treatment"])*self.te+int(c["no_adjacent_biological"])*self.be
    def objective(self):
        w=self.p.spec["weights"]
        return (w["row"]*self.row_ss+w["column"]*self.col_ss+w["adjacent_treatment"]*self.te+w["adjacent_biological"]*self.be)/max(1,self.p.n)
    def swap(self,i,j):
        p=self.p; a,b=self.layout[i],self.layout[j]
        affected={(min(x,y),max(x,y)) for x in (i,j) for y in p.neighbors[x]}
        for x,y in affected:
            te,be=self.edge(x,y); self.te-=te; self.be-=be
        changes=defaultdict(int)
        for pos,old,new in ((i,a,b),(j,b,a)):
            r,c=divmod(pos,p.cols)
            for u,sign in ((old,-1),(new,1)):
                if u>=0:
                    changes[("rt",p.t[u],r)]+=sign; changes[("ct",p.t[u],c)]+=sign
                    changes[("rb",p.b[u],r)]+=sign; changes[("cb",p.b[u],c)]+=sign
        caps={"rt":"max_treatment_per_row","ct":"max_treatment_per_column","rb":"max_biological_per_row","cb":"max_biological_per_column"}
        for (arr_name,g,level),delta in changes.items():
            if not delta: continue
            arr=getattr(self,arr_name); old,new=arr[g][level],arr[g][level]+delta
            if arr_name=="rt":
                target=p.row_targets[g][level]; self.row_ss+=(new-target)**2-(old-target)**2
            elif arr_name=="ct":
                target=p.col_targets[g][level]; self.col_ss+=(new-target)**2-(old-target)**2
            cap=p.spec["constraints"][caps[arr_name]]
            if cap is not None: self.cap+=max(0,new-cap)-max(0,old-cap)
            arr[g][level]=new
        self.layout[i],self.layout[j]=b,a
        for x,y in affected:
            te,be=self.edge(x,y); self.te+=te; self.be+=be


def _seed(seed,candidate):
    return int(hashlib.sha256(f"plate-ledger-v1:{seed}:{candidate}".encode()).hexdigest()[:16],16)


def _exact(p,seed):
    positions=list(p.movable); random.Random(_seed(seed,0)).shuffle(positions)
    best,best_score,evaluated,feasible=None,math.inf,0,0
    for placement in itertools.permutations(positions,len(p.free_units)):
        layout=[-1]*p.size
        for pos,u in p.fixed.items(): layout[pos]=u
        for pos,u in zip(placement,p.free_units): layout[pos]=u
        evaluated+=1
        if violation_details(p,layout): continue
        feasible+=1; score=SearchState(p,layout).objective()
        if score<best_score-1e-12: best_score,best=score,layout
    if best is None:
        raise DesignError(f"Exhaustive search proved infeasibility across {evaluated} assignments.","proven_infeasible",["All small-board assignments violate a hard constraint."])
    metrics=diagnose(p.spec,best)
    candidate={"candidate":0,"seed":_seed(seed,0),"feasible":True,"objective":metrics["objective"],"initial_objective":None,"initial_hard_violations":None,
               "evaluated":evaluated,"feasible_assignments":feasible,"accepted":0,"trace":[],"metrics":metrics,"layout":best}
    return {"method":"exact","optimality":"global_for_declared_objective","layout":best,"metrics":metrics,"selected_candidate":0,"candidates":[candidate],"seed":seed,
            "settings":{"candidates":1,"iterations":0,"exact_eligible_limit":8}}


def solve(spec,seed=20261202,candidates=6,iterations=20000,method="auto",initializer="hybrid",feasibility_nodes=20000,feasibility_work=5000000):
    integer(seed,"seed",0,2**63-1); integer(candidates,"candidates",1,64); integer(iterations,"iterations",0,2000000)
    integer(feasibility_nodes,"feasibility_nodes",0,10000000); integer(feasibility_work,"feasibility_work",0,1000000000)
    if initializer not in {"hybrid","csp","random"}: raise DesignError("initializer must be hybrid, csp or random.")
    if method not in {"auto","exact","heuristic"}: raise DesignError("method must be auto, exact or heuristic.")
    spec=normalize_spec(spec); p=Problem(spec); checks=explain(spec)
    if checks["proofs"]: raise DesignError("Design is provably infeasible. "+checks["proofs"][0],"proven_infeasible",checks["proofs"])
    if method=="exact" and len(p.eligible)>8: raise DesignError("Exact enumeration is limited to 8 eligible wells.")
    if len(p.eligible)<=8 and method!="heuristic": return _exact(p,seed)
    results=[]; w=spec["weights"]
    # One hard violation dominates the full soft-cost range.
    penalty=1+2*max(1,p.n)*(w["row"]+w["column"])+4*(w["adjacent_treatment"]+w["adjacent_biological"])
    for candidate_id in range(candidates):
        cs=_seed(seed,candidate_id); rng=random.Random(cs)
        values=list(p.free_units)+[-1]*(len(p.movable)-len(p.free_units)); rng.shuffle(values)
        layout=[-1]*p.size
        for pos,u in p.fixed.items(): layout[pos]=u
        for pos,u in zip(p.movable,values): layout[pos]=u
        init={"schema_version":1,"method":"random","status":"not_requested","reason":"explicit_random_baseline",
              "node_limit":feasibility_nodes,"work_limit":feasibility_work,"nodes":0,"work":0,"backtracks":0,"prunes":0,
              "work_model":"not_requested","work_breakdown":{}}
        if initializer!="random":
            from .feasibility import initialize
            init=initialize(p,cs,feasibility_nodes,feasibility_work,"csp" if initializer=="csp" else "auto")
            initial_witness=init.pop("layout")
            if init["status"]=="infeasible":
                raise DesignError("Constructive feasibility search proved infeasibility: "+init["proof"]["kind"],"proven_infeasible",[init])
            if init["status"]=="feasible":
                if initial_witness is None or violation_details(p,initial_witness): raise RuntimeError("Initializer supplied an invalid hard-constraint witness.")
                layout=initial_witness
        initial_layout=list(layout)
        state=SearchState(p,layout); initial_obj,initial_hard=state.objective(),state.hard()
        best=list(layout) if initial_hard==0 else None
        best_score=initial_obj if best is not None else math.inf
        best_hard=initial_hard; accepted=evaluated=0
        trace=[{"iteration":0,"best_objective":best_score if best is not None else None,"best_hard":best_hard}]
        steps=iterations if len(p.movable)>1 else 0
        for step in range(1,steps+1):
            i,j=rng.sample(p.movable,2)
            if state.layout[i]==state.layout[j]: continue
            evaluated+=1; old_hard,old_obj=state.hard(),state.objective()
            state.swap(i,j); new_hard,new_obj=state.hard(),state.objective()
            delta=(new_hard-old_hard)*penalty+(new_obj-old_obj)
            progress=((step-1)%max(1,steps//4))/max(1,steps//4)
            temperature=(.7*penalty if old_hard else .07)*(.003**progress)
            if delta<=1e-12 or rng.random()<math.exp(-min(745.,max(0.,delta/max(temperature,1e-12)))):
                accepted+=1; best_hard=min(best_hard,new_hard)
                if new_hard==0 and new_obj<best_score-1e-10: best,best_score=list(state.layout),new_obj
            else: state.swap(i,j)
            if step%max(1,steps//20)==0:
                trace.append({"iteration":step,"best_objective":best_score if best is not None else None,"best_hard":best_hard})
        metrics=diagnose(spec,best) if best is not None else None
        if metrics and metrics["hard_violations"]: raise RuntimeError("Internal solver invariant failed: invalid feasible incumbent.")
        results.append({"candidate":candidate_id,"seed":cs,"feasible":best is not None,"objective":metrics["objective"] if metrics else None,
                        "initial_objective":initial_obj,"initial_hard_violations":initial_hard,"best_hard_violations":best_hard,
                        "initialization":init,"initial_layout":initial_layout,
                        "attempted_swaps":steps,"evaluated":evaluated,"accepted":accepted,"trace":trace,"metrics":metrics,"layout":best})
    feasible=[c for c in results if c["feasible"]]
    if not feasible:
        raise DesignError(f"No feasible layout found within {candidates} candidates × {iterations} swaps. This is not an infeasibility proof. Increase the budget or review conflicting constraints.","search_exhausted",
                          [{k:v for k,v in c.items() if k not in {"layout","initial_layout","metrics","trace"}} for c in results])
    selected=min(feasible,key=lambda c:(c["objective"],c["candidate"]))
    return {"method":"annealed_swaps" if initializer=="random" else "structured_annealed_swaps","solver_version":"annealed-swaps-1" if initializer=="random" else "structured-swaps-3",
            "initialization_schema_version":1,"optimality":"best_feasible_found_not_proven","layout":selected["layout"],"metrics":selected["metrics"],
            "selected_candidate":selected["candidate"],"candidates":results,"seed":seed,
            "settings":{"candidates":candidates,"iterations":iterations,"exact_eligible_limit":8,"initializer":initializer,"feasibility_nodes":feasibility_nodes,"feasibility_work":feasibility_work}}

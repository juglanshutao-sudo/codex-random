"""Shrink a certified contradiction and substantiate each essential claim."""
import allen
import proofcheck
import proofs


def subset(doc, selected):
    return {"intervals": doc["intervals"],
            "constraints": [row for row in doc["constraints"] if row["id"] in selected]}


def cited_rows(certificate):
    cited = set()
    for node in certificate["nodes"]:
        if "cycle" in node:
            cited.update(cid for _, _, cid in node["cycle"] if cid is not None)
        else:
            cited.add(node.get("split", node.get("empty")))
    return cited


def reduce_core(doc, initial_budget, reduction_budget, certificate=None):
    allen.validate(doc)
    if any(type(value) is not int or value < 0 for value in (initial_budget, reduction_budget)):
        raise ValueError("budgets must be nonnegative integers")
    if certificate is None:
        source = proofs.prove(doc, initial_budget)
        if source["status"] != "unsat":
            return source
        certificate = source["certificate"]
        initial_nodes = source["search"]["nodes"]
    else:
        proofcheck.check(doc, certificate)
        initial_nodes = 0

    keep = cited_rows(certificate)
    witnesses = {}
    spent = 0
    attempts = []
    cited_count = len(keep)
    for row in doc["constraints"]:
        cid = row["id"]
        if cid not in keep:
            continue
        if spent == reduction_budget:
            break
        trial_doc = subset(doc, keep - {cid})
        trial = proofs.prove(trial_doc, reduction_budget-spent)
        spent += trial["search"]["nodes"]
        attempts.append({"without": cid, "status": trial["status"], "nodes": trial["search"]["nodes"]})
        if trial["status"] == "sat":
            witnesses[cid] = trial["model"]
        elif trial["status"] == "unsat":
            certificate = trial["certificate"]
            keep = cited_rows(certificate)
    reduced = subset(doc,keep)
    certificate = {**certificate, "network_sha256": proofs.fingerprint(reduced)}
    unresolved = [row["id"] for row in reduced["constraints"] if row["id"] not in witnesses]
    core = {"source_sha256": proofs.fingerprint(doc), "network": reduced,
            "certificate": certificate, "necessity_witnesses": witnesses,
            "unresolved": unresolved, "minimality": "unresolved" if unresolved else "irreducible"}
    return {"status": "unsat", "core": core,
            "reduction": {"source_rows": len(doc["constraints"]), "cited_rows": cited_count,
                          "core_rows": len(keep), "initial_nodes": initial_nodes,
                          "nodes": spent, "budget": reduction_budget, "trials": attempts}}


def check_core(doc, core):
    if not isinstance(core, dict) or core.get("source_sha256") != proofs.fingerprint(doc):
        raise ValueError("core is not bound to the supplied source network")
    reduced = core.get("network")
    allen.validate(reduced)
    ids = [row["id"] for row in reduced["constraints"]]
    if reduced != subset(doc, set(ids)):
        raise ValueError("core is not an unchanged, ordered subset of the original claims")
    check = proofcheck.check(reduced, core.get("certificate"))
    witnesses = core.get("necessity_witnesses")
    if not isinstance(witnesses,dict) or not set(witnesses).issubset(ids):
        raise ValueError("invalid necessity witness IDs")
    for cid, model in witnesses.items():
        other = subset(reduced, set(ids)-{cid})
        if not allen.replay(other,model)["valid"]:
            raise ValueError(f"invalid necessity witness after removing {cid}")
    missing = [cid for cid in ids if cid not in witnesses]
    minimality = "unresolved" if missing else "irreducible"
    if missing != core.get("unresolved") or minimality != core.get("minimality"):
        raise ValueError("minimality label does not match witnessed claims")
    return {"valid":True, "minimality": minimality, "claim_ids":ids,
            "contradictions":check["contradictions"], "verified_necessity":len(witnesses),
            "unresolved":missing}

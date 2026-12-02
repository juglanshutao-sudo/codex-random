"""Join static evidence with independently executed evidence; render exports."""
from __future__ import annotations

import json

from . import __version__
from .analysis import analyze_static
from .interpreter import explore


def diagnostic_key(diagnostic):
    return tuple(diagnostic[k] for k in ("node", "code", "subject", "loan"))


def check(program, mode="nll", fixed_inputs=None, max_steps=10000, max_states=100000,
          max_witnesses=32):
    static = analyze_static(program, mode)
    concrete = explore(program, mode, fixed_inputs, max_steps, max_states, max_witnesses)
    witnesses = {diagnostic_key(w["diagnostic"]): w["id"] for w in concrete["witnesses"]}
    observed = {diagnostic_key(o["diagnostic"]) for o in concrete["outcomes"] if "diagnostic" in o}
    static_keys = {diagnostic_key(d) for d in static["diagnostics"]}
    unmatched = [o["diagnostic"] for o in concrete["outcomes"]
                 if "diagnostic" in o and diagnostic_key(o["diagnostic"]) not in static_keys]
    for diagnostic in static["diagnostics"]:
        key = diagnostic_key(diagnostic)
        if key in witnesses:
            diagnostic["witness_ids"] = [witnesses[key]]
            diagnostic["classification"] = "confirmed"
        elif key in observed:
            diagnostic["classification"] = "observed_witness_not_saved"
        diagnostic["witness_status"] = ("saved" if key in witnesses else "observed_but_save_budget_exceeded"
                                         if key in observed else "not_observed_before_first_error")
    if unmatched or static["explanation_failures"]:
        status, exit_code = "internal_disagreement", 4
    elif concrete["error_inputs"]:
        status, exit_code = "witnessed_error", 1
    elif not concrete["complete"]:
        status, exit_code = "inconclusive", 3
    elif static["diagnostics"]:
        status, exit_code = "static_may_only", 1
    else:
        status, exit_code = "accepted", 0
    return {"schema": "borrow-lens-report/v1", "version": __version__, "status": status,
            "exit_code": exit_code, "source": {"name": program.filename, "sha256": program.sha256},
            "lifetime_mode": mode,
            "scope_notice": "Custom finite ownership IR, not Rust. Static may diagnostics include syntactic CFG paths. Concrete execution stops at each input's first error.",
            "summary": {"static_diagnostics": len(static["diagnostics"]),
                        "confirmed_diagnostics": len(witnesses), "saved_witnesses": len(concrete["witnesses"]),
                        "concrete_complete": concrete["complete"], "concrete_error_inputs": concrete["error_inputs"]},
            "static": static, "concrete": concrete, "internal_unmatched_errors": unmatched}


LABELS = {"accepted": "ACCEPTED in the declared IR model",
          "static_may_only": "STATIC MAY ONLY: no concrete first-error witness found",
          "witnessed_error": "WITNESSED ERROR: concrete input reaches a violation",
          "inconclusive": "INCONCLUSIVE: execution budget exhausted",
          "internal_disagreement": "INTERNAL DISAGREEMENT: static, concrete or liveness explanation results differ"}


def text_report(program, report, details=False):
    summary, concrete = report["summary"], report["concrete"]
    lines = [f"Borrow Lens {report['version']} | {LABELS[report['status']]}",
             f"Source: {program.filename} | lifetime: {report['lifetime_mode']}",
             "Model: custom ownership IR; this is not a Rust compiler.",
             f"Static may diagnostics: {summary['static_diagnostics']} | saved witnesses: {summary['saved_witnesses']}",
             f"Concrete inputs: {concrete['input_assignments_checked']}/{concrete['input_assignments_total']} | "
             f"states: {concrete['states_executed']} | complete: {str(concrete['complete']).lower()}",
             f"Concrete scope: {concrete['scope']} | closed cycles: {concrete['closed_cycles']}"]
    if concrete["closed_cycles"]:
        lines.append("Closed repeated states establish safety for those inputs in this finite model; they do not establish termination.")
    if not concrete["complete"]:
        lines.append("Budget limit: absence of a witness is NOT proof of safety or unreachability.")
        lines.extend(f"  {reason}" for reason in concrete["truncations"])
    source_lines = program.source.splitlines()
    for d in report["static"]["diagnostics"]:
        span = d["span"]
        lines.extend(["", f"{d['id']} {d['code']} [{d['classification']}] "
                      f"{program.filename}:{span['line']}:{span['column']}", f"  {d['message']}",
                      f"  {source_lines[span['line'] - 1]}",
                      "  " + " " * (span["column"] - 1) + "^" * max(1, min(span["length"], 80))])
        if d["loan"] is not None:
            loan = program.instructions[d["loan"]]
            lines.append(f"  Loan L{loan.id} starts at line {loan.span.line}: {loan.text}")
        if d["facts"].get("possible_states"):
            lines.append("  Possible states: " + ", ".join(d["facts"]["possible_states"]))
        explanation = d.get("why_live")
        if explanation:
            if explanation["kind"] == "syntactic_cfg_future_use":
                path = " -> ".join(f"n{s['node']}(line {s['span']['line']})" for s in explanation["steps"])
                target = explanation["target_use"]
                lines.extend([
                    f"  Why live [STATIC CFG; not an execution witness]: '{explanation['reference']}'",
                    f"  Shortest use-before-rebind path ({explanation['edge_count']} edges): {path}",
                    f"  Next use at line {target['span']['line']}: {target['instruction']}",
                    "  Branch feasibility is not checked; this is not continuation after the error.",
                ])
                if details:
                    for step in explanation["steps"]:
                        lines.append(f"    syntax n{step['node']} | {step['block']} | {step['instruction']}")
            elif explanation["kind"] == "lexical_binding":
                lines.append(f"  Why live [lexical binding]: '{explanation['reference']}' remains bound until drop/rebind/return.")
                lines.append("  This mode needs no future-use path; none is asserted.")
            else:
                lines.append("  WHY-LIVE INTERNAL MISMATCH: no syntactic future-use path was found.")
        if d["witness_ids"]:
            lines.append("  Replayable witness: " + ", ".join(d["witness_ids"]))
        else:
            lines.append("  No saved witness for this diagnostic; do not treat the may path as executable.")
    if report["static"]["diagnostics"] and not concrete["error_inputs"] and concrete["complete"]:
        lines.append("\nAll selected input runs closed without an error. Static may results retain infeasible CFG combinations.")
    elif any(not d["witness_ids"] for d in report["static"]["diagnostics"]):
        lines.append("\nUnmatched static diagnostics may involve infeasible combinations or paths after an earlier error.")
    for witness in concrete["witnesses"]:
        assignment = ", ".join(f"{k}={str(v).lower()}" for k, v in witness["inputs"].items()) or "(no inputs)"
        lines.extend(["", f"{witness['id']} inputs: {assignment}",
                      "  Executed path: " + " -> ".join(f"n{n}" for n in witness["node_path"]),
                      f"  First violation: {witness['diagnostic']['code']} at line {witness['diagnostic']['span']['line']}"])
    if details:
        lines.extend(["", "CFG / liveness (all syntactic successors, including infeasible boolean paths)"])
        for node in report["static"]["nodes"]:
            live = ",".join(node["live_in"]) or "-"
            outgoing = ",".join(node["live_out"]) or "-"
            lines.append(f"  n{node['id']} line {node['span']['line']} {node['block']}: {node['text']}")
            lines.append(f"      in={{{live}}} out={{{outgoing}}} next={node['successors']}")
        lines.extend(["", "Loan regions are CFG point sets, not source-line intervals."])
        for region in report["static"]["loan_regions"]:
            lines.append(f"  L{region['loan']} {region['kind']} {region['owner']} via {region['reference']}: "
                         f"active on entry {region['active_on_entry']}; end edges {region['ends_on_edges']}")
    lines.append("\nSave evidence with --format json --output report.json --witness-dir witnesses.")
    lines.append("Replay a saved witness: python -m borrow_lens replay SOURCE witnesses/W001.json")
    return "\n".join(lines) + "\n"


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def dot_report(program, report, focus_diagnostic=None):
    confirmed = {d["node"] for d in report["static"]["diagnostics"] if d["witness_ids"]}
    maybe = {d["node"] for d in report["static"]["diagnostics"]} - confirmed
    diagnostics = report["static"]["diagnostics"]
    if focus_diagnostic is not None:
        diagnostics = [d for d in diagnostics if d["id"] == focus_diagnostic]
        if not diagnostics:
            raise ValueError(f"unknown DOT focus '{focus_diagnostic}'; use a diagnostic ID from the report")
        if "why_live" not in diagnostics[0]:
            raise ValueError(f"DOT focus '{focus_diagnostic}' has no BL004 borrow-conflict explanation")
    highlighted, target_uses = {}, {}
    for diagnostic in diagnostics:
        explanation = diagnostic.get("why_live", {})
        if explanation.get("kind") != "syntactic_cfg_future_use":
            continue
        target_uses.setdefault(explanation["target_use"]["node"], []).append(diagnostic["id"])
        for edge in explanation["edges"]:
            highlighted.setdefault((edge["from"], edge["to"], edge["successor_index"]), []).append(diagnostic["id"])
    quote = lambda value: json.dumps(value, ensure_ascii=False)
    legend = (f"Borrow Lens {report['version']}\nred nodes: witnessed error | amber: static may\n"
              "teal dashes: why-live syntax, NOT execution")
    if focus_diagnostic:
        legend += f"\nwhy-live focus: {focus_diagnostic}"
    lines = ["digraph BorrowLens {", '  rankdir=TB;',
             f'  graph [label={quote(legend)}, labelloc=t, bgcolor="white", fontname="sans-serif", fontsize=12];',
             '  node [shape=box, fontname="monospace", fontsize=11, style="rounded,filled", fillcolor="#f5f5f2"];']
    for node in report["static"]["nodes"]:
        n = node["id"]
        label = f"n{n} | line {node['span']['line']} | {node['block']}\n{node['text']}\nlive: {', '.join(node['live_in']) or '-'}"
        color = "#ffd4cb" if n in confirmed else "#fff0bd" if n in maybe else "#f5f5f2"
        style = "dashed,filled" if not node["reachable_in_syntactic_cfg"] else "rounded,filled"
        extra = ""
        if n in target_uses:
            label += "\nnext use for " + ", ".join(target_uses[n]) + " (syntax)"
            extra = ', color="#167c80", penwidth=2, peripheries=2'
        lines.append(f"  n{n} [label={quote(label)}, fillcolor={quote(color)}, style={quote(style)}{extra}];")
        for index, successor in enumerate(node["successors"]):
            edge_label = ("true" if index == 0 else "false") if program.instructions[n].op == "branch" else ""
            ids = highlighted.get((n, successor, index))
            attributes = ""
            if ids:
                edge_label += ("\n" if edge_label else "") + "why-live " + ", ".join(ids)
                attributes = ', color="#167c80", fontcolor="#167c80", style=dashed, penwidth=2'
            lines.append(f"  n{n} -> n{successor} [label={quote(edge_label)}{attributes}];")
    lines.append("}")
    return "\n".join(lines) + "\n"

"""Extract a directed, instance-specific envy proof from an audited allocation."""
from fractions import Fraction
from model import PEOPLE


def comparison(cake, cert, observer, rival):
    """The caller must audit the certificate. Reintegrate components at their endpoints."""
    if observer == rival or observer not in PEOPLE or rival not in PEOPLE:
        raise ValueError("choose two different people from A, B, C")

    def value(span):
        left, right = map(Fraction, span)
        total = Fraction(0)
        for a, b, density in zip(cake.grid, cake.grid[1:], cake.densities[observer]):
            width = max(0, min(right, b) - max(left, a))
            total += density * width
        return total

    def component(piece):
        if piece is None:
            return {"id": None, "value": "0"}
        return {"id": piece["id"], "value": str(value(piece["span"]))}

    ledger = cert["allocation"]
    rows = {}
    for phase, prefix in (("main","M"), ("tail","T")):
        def get_piece(person):
            return next((p for p in ledger[person] if p["id"].startswith(prefix)), None)
        own, other = component(get_piece(observer)), component(get_piece(rival))
        rows[phase] = {"own": own, "other": other,
                       "margin": str(Fraction(own["value"]) - Fraction(other["value"]))}

    own = Fraction(cert["values"][observer][observer])
    other = Fraction(cert["values"][observer][rival])
    margin = own - other
    main_margin, tail_margin = (Fraction(rows[k]["margin"]) for k in ("main","tail"))
    if main_margin + tail_margin != margin or main_margin < 0 or margin < 0:
        raise ValueError("pairwise margins disagree with the audited valuation matrix")
    events = cert["events"]
    allocations = {(e["phase"],e["actor"]): i for i,e in enumerate(events,1) if e["op"] == "take"}
    steps = sorted({1,2,allocations["main",observer],allocations["main",rival]})
    trim = next(e for e in events if e["op"] == "trim")
    identity = None
    if trim["piece"] is None:
        reason = "no_trimming"
    else:
        holder = next(who for who in PEOPLE if ledger[who][0]["id"] == trim["piece"])
        divider = next(who for who in ("B","C") if who != holder)
        tail_step, tail_event = next((i,e) for i,e in enumerate(events,1) if e["op"] == "thirds" and e["phase"] == "tail")
        steps = sorted(set(steps) | {tail_step, allocations["tail",observer], allocations["tail",rival]})
        if observer == "A" and rival == holder:
            reason = "cutter_dominates_holder"
            tail_mass = value(tail_event["span"])
            reconstructed = Fraction(rows["main"]["other"]["value"]) + tail_mass
            if reconstructed != Fraction(rows["main"]["own"]["value"]):
                raise ValueError("original-third reconstruction failed")
            identity = {"holder":holder, "trimmings_value":str(tail_mass),
                        "restored_main_value":str(reconstructed)}
        elif observer == holder:
            reason = "holder_picked_first"
        elif observer == divider:
            reason = "divider_cut_equal_trimmings"
        else:
            reason = "cutter_picked_before_divider"
        if identity is None and tail_margin < 0:
            raise ValueError("tail margin contradicts the recorded roles")
    return {"profile_sha256":cert["profile_sha256"], "observer":observer, "rival":rival, "parts":rows,
            "own_total":str(own), "rival_total":str(other), "margin":str(margin), "reason":reason,
            "reconstruction":identity, "steps":steps}


def render(proof):
    who, rival, parts = proof["observer"], proof["rival"], proof["parts"]
    lines = [f"{who}'s valuation of {who}'s and {rival}'s plates:"]
    for phase, row in parts.items():
        a, b = row["own"], row["other"]
        lines.append(f"  {phase}: {a['id'] or 'none'} ({a['value']}) - {b['id'] or 'none'} ({b['value']}) = {row['margin']}")
    reason = proof["reason"]
    explanations = {
        "no_trimming": "B had tied leaders. All value comes from the main pieces.",
        "holder_picked_first": f"{who} held the trimmed main and chose first among all trimmings.",
        "divider_cut_equal_trimmings": f"{who} cut the trimmings into three parts of equal personal value.",
        "cutter_picked_before_divider": f"A picked a trimming before {rival}, who divided the trimmings.",
    }
    if reason == "cutter_dominates_holder":
        r = proof["reconstruction"]
        lines.append(f"A values {rival}'s trimmed main plus ALL trimmings at {parts['main']['other']['value']} + "
                     f"{r['trimmings_value']} = {r['restored_main_value']}, equal to A's original third.")
    else:
        lines.append(explanations[reason])
    lines += [f"Total: {proof['own_total']} - {proof['rival_total']} = {proof['margin']}.",
              "Replay steps: " + ", ".join(map(str,proof["steps"]))]
    return "\n".join(lines)

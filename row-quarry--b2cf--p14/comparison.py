"""Compare a chosen phrase after octave placement, using the candidate IDs from search."""
from score import arrange


def compare(spec, result, section, part):
    if not 1 <= section <= len(spec["sections"]):
        raise ValueError(f"section must be in 1..{len(spec['sections'])}")
    candidates = []
    for pick, candidate in enumerate(result["candidates"], 1):
        performed = arrange(spec, candidate["row"])
        pitches = [n["midi"] for n in performed["notes"]
                   if n["section"] == section and n["part"] == part]
        steps = [b-a for a,b in zip(pitches,pitches[1:])]
        candidates.append(dict(pick=pick, midi=pitches, span=max(pitches)-min(pitches),
                               max_leap=max(abs(x) for x in steps),
                               turns=sum(a*b<0 for a,b in zip(steps,steps[1:])),
                               direction="".join("↑" if x>0 else "↓" for x in steps),
                               signed_steps=steps))
    return dict(section=section, part=part, form=spec["sections"][section-1][part],
                status=result["status"], candidates=candidates)


def comparison_table(data):
    lines = [f"Section {data['section']} · {data['part']} · {data['form']} · {data['status']}",
             "Pick   MIDI range  Span  Max leap  Turns  Direction"]
    for c in data["candidates"]:
        register = f"{min(c['midi'])}..{max(c['midi'])}"
        lines.append(f"{c['pick']:>4}   {register:<10}  {c['span']:>3}       "
                     f"{c['max_leap']:>3}    {c['turns']:>3}  {c['direction']}")
    return "\n".join(lines)

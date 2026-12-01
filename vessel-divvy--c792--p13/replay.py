"""Render verified bundle transitions and numerical EF1 witnesses for a class."""
import json

from model import exact_text
from verify import verify


def quoted(value):
    return json.dumps(value, ensure_ascii=False)


def narrate(case, certificate, selected=None):
    lines = []

    def describe(k, step, old, old_values, new, new_values):
        if selected is not None and k != selected:
            return
        if step['action'] == 'give':
            agent = step['to']
            lines.append(f"Step {k}. Give {quoted(step['good'])} to {quoted(agent)}")
            sources = ', '.join(quoted(a) for a in step['sources'])
            lines.append(f"  Unenvied before the gift: {sources}")
            affected = [agent]
        else:
            affected = step['cycle']
            lines.append(f"Step {k}. Rotate {len(affected)} bundles")
        for i, agent in enumerate(affected):
            if step['action'] == 'rotate':
                donor = affected[(i + 1) % len(affected)]
                lines.append(f"  {quoted(agent)} receives {quoted(new[agent])} from {quoted(donor)}")
            lines.append(f"  Holdings {quoted(old[agent])} -> {quoted(new[agent])}")
            before = exact_text(old_values[agent][agent])
            after = exact_text(new_values[agent][agent])
            lines.append(f"  Own value {before} -> {after}")
        lines.append('')

    pair_count = verify(case, certificate, on_step=describe)
    count = len(certificate['steps'])
    if selected is not None and not 1 <= selected <= count:
        raise ValueError(f"requested step {selected}, but the trace contains {count} steps")
    if selected is None:
        lines.append('Final allocation')
        for agent in case.agents:
            lines.append(f"  {quoted(agent)} holds {quoted(certificate['allocation'][agent])}")
        lines.extend(['', f"Ordered EF1 comparisons ({pair_count})"])
        values = {a:dict(zip(case.goods,row)) for a,row in zip(case.agents,case.values)}
        for row in certificate['ef1']:
            observer, holder = row['observer'], row['holder']
            own, other, item = row['own'], row['other'], row['remove']
            names = f"  {quoted(observer)} viewing {quoted(holder)}"
            if item is None:
                lines.append(f"{names}: {own} >= {other}, no removal needed")
            else:
                removed = exact_text(values[observer][item])
                lines.append(f"{names}: {own} < {other}, remove {quoted(item)} ({removed}), "
                             f"leaving {row['after']} <= {own}")
    header = f"Verified {len(case.goods)} goods, {count} steps and {pair_count} ordered EF1 comparisons."
    return '\n'.join([header, '', *lines]).rstrip() + '\n'

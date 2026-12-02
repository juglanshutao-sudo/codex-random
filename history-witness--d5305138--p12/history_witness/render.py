"""Dependency-free accessible SVG interval/evidence sheet (not a screenshot)."""
from html import escape as _escape


def escape(value):
    # XML 1.0 forbids control characters that JSON legitimately permits.
    clean = "".join(c if c in "\t\n\r" or 0x20 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF else "�" for c in str(value))
    return _escape(clean)
import json
from .io import write_text


def render_svg(history, analysis=None):
    analysis = analysis or {"status": "unanalysed", "reason": "intervals_only"}
    if analysis.get("history_sha256", history.digest) != history.digest:
        raise ValueError("analysis belongs to a different history")
    status = analysis["status"]
    accent = {"linearizable": "#15746a", "nonlinearizable": "#a93d27", "unknown": "#98711d"}.get(status, "#4c5963")
    order = analysis.get("witness", {}).get("order", [])
    ranks = {step["id"]: i + 1 for i, step in enumerate(order)}
    width, left, right, top, row = 1240, 272, 1188, 194, 64
    count = len(history.operations)
    ledger_y = top + count * row + 84
    height = ledger_y + count * 62 + 90
    last = max(1, len(history.records) - 1)
    def x(index):
        return left + (right - left) * index / (last + 1)
    def text(px, py, value, size=14, color="#26332f", weight="400", anchor="start"):
        return f'<text x="{px:.2f}" y="{py:.2f}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'
    def brief(value, limit=100):
        s = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        return s if len(s) <= limit else s[:limit - 1] + "…"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
             '<title id="title">History Witness — invocation intervals</title>',
             '<desc id="description">Calls and actual responses in recorded event order. Dashed open intervals are pending or uncertain; numbered circles show a valid witness order, not measured linearization timestamps. Summarized operation details follow; complete data remains in the JSON history.</desc>',
             f'<rect width="{width}" height="{height}" fill="#f5f3ec"/>',
             '<g font-family="DejaVu Sans, sans-serif">',
             text(32, 42, "HISTORY WITNESS", 13, "#59645d", "700"),
             text(32, 84, "Concurrent operations, one exact question", 29, "#182a24", "700"),
             text(32, 118, f'{history.meta["model"]}  /  {count} operations  /  {history.meta["clock"]}', 15),
             text(1208, 42, status.upper(), 16, accent, "700", "end"),
             text(1208, 118, analysis.get("reason", ""), 13, accent, anchor="end"),
             '<line x1="32" x2="1208" y1="142" y2="142" stroke="#c9cfc2"/>',
             text(32, 168, "OPERATION / CLIENT", 11, "#59645d", "700"),
             text(left, 168, "RECORDED EVENT ORDER   →", 11, "#59645d", "700")]
    ticks = sorted(set(round(i * (last + 1) / min(last + 1, 12)) for i in range(min(last + 1, 12) + 1)))
    for tick in ticks:
        parts += [f'<line x1="{x(tick):.2f}" x2="{x(tick):.2f}" y1="180" y2="{top + count * row}" stroke="#dbe0d5"/>',
                  text(x(tick), top + count * row + 24, tick, 11, "#59645d", anchor="middle")]
    for index, op in enumerate(history.operations):
        y = top + index * row + 18
        end = op.end if op.end is not None else last + 1
        a, b = x(op.call), x(end)
        label = op.id if op.id == op.client else f'{op.id}  ·  {op.client}'
        parts += [text(32, y - 2, label[:30] + ("…" if len(label) > 30 else ""), 13, weight="700"),
                  text(32, y + 18, op.name + " / " + op.status, 12, "#59645d")]
        dashed = ' stroke-dasharray="10 8"' if op.pending else ""
        color = "#98711d" if op.pending else ("#7d8880" if op.status == "fail" else accent)
        title = f'{op.id} {op.name} {brief(op.args, 1000)} — {op.status} {brief(op.result, 1000)}'
        parts += [f'<g><title>{escape(title)}</title>',
                  f'<line x1="{a:.2f}" x2="{b:.2f}" y1="{y}" y2="{y}" stroke="{color}" stroke-width="{6 if op.pending else 10}" stroke-linecap="{'butt' if op.pending else 'round'}"{dashed}/>',
                  f'<line x1="{a:.2f}" x2="{a:.2f}" y1="{y - 12}" y2="{y + 12}" stroke="{color}" stroke-width="2"/>']
        if op.pending:
            if op.terminal is not None:
                ix = x(op.terminal)
                parts.append(f'<path d="M {ix:.2f} {y - 9} L {ix + 8:.2f} {y} L {ix:.2f} {y + 9} L {ix - 8:.2f} {y} Z" fill="#f5f3ec" stroke="{color}" stroke-width="2"/>')
            parts.append(f'<path d="M {b - 8:.2f} {y - 9} L {b:.2f} {y} L {b - 8:.2f} {y + 9}" fill="none" stroke="{color}" stroke-width="2"/>')
        else:
            parts.append(f'<line x1="{b:.2f}" x2="{b:.2f}" y1="{y - 12}" y2="{y + 12}" stroke="{color}" stroke-width="2"/>')
        if op.id in ranks:
            mid = (a + b) / 2
            parts += [f'<circle cx="{mid:.2f}" cy="{y}" r="15" fill="#f5f3ec" stroke="{color}" stroke-width="2"/>',
                      text(mid, y + 5, ranks[op.id], 12, color, "700", "middle")]
        parts.append('</g>')
    if not history.operations:
        parts.append(text(left, top + 8, "Empty history — no calls recorded", 15))
    parts += [text(32, ledger_y - 40, "READING THIS EVIDENCE", 11, "#59645d", "700"),
              text(272, ledger_y - 40, "Caps = call / response. Dashed = unresolved; diamond = info event. Circles = witness order, not time.", 12),
              f'<line x1="32" x2="1208" y1="{ledger_y - 20}" y2="{ledger_y - 20}" stroke="#c9cfc2"/>']
    for index, op in enumerate(history.operations):
        y = ledger_y + index * 62 + 8
        result = "unknown completion" if op.pending else ("guaranteed no effect" if op.status == "fail" else brief(op.result, 90))
        if op.pending and order:
            step = next((s for s in order if s["id"] == op.id), None)
            result = f'inferred completion → {brief(step["result"], 70)}' if step else "deleted unresolved invocation"
        parts += [text(32, y, f'{ranks.get(op.id, "—")}  {op.id}'[:32], 13, accent, "700"),
                  text(272, y, f'{op.name}({brief(op.args, 90)})', 13),
                  text(272, y + 21, f'→ {result}', 13, "#59645d")]
    parts += [text(32, height - 26, f'SHA-256 {history.digest}  ·  Rendered SVG, no browser capture', 11, "#59645d"), '</g></svg>']
    return "\n".join(parts)


def write_svg(path, history, analysis=None):
    write_text(path, render_svg(history, analysis))

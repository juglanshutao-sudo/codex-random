"""Actual-event SVG, explicitly a diagram and not a browser screenshot."""
from html import escape


def timeline(events, stats, limit=30):
    sends = [e for e in events if e["event"] == "transmit"][:limit]
    included = {e["tx"] for e in sends}
    selected = [e for e in events if e.get("tx") in included and e["event"] in {"transmit", "arrival", "packet_drop", "packet_expire"}]
    height = 190 + 23 * len(selected)
    positions = {e["id"]: 125 + 23 * i for i, e in enumerate(selected)}
    origins = {e["tx"]: (positions[e["id"]], e) for e in sends}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}" role="img" aria-labelledby="title desc">',
             '<title id="title">Window Courier observed packet timeline</title>',
             '<desc id="desc">Arrows link actual sends and arrivals. Vertical spacing is event order; printed ticks are time. Drops and expirations are retained.</desc>',
             f'<rect width="1120" height="{height}" fill="#f7f5ee"/>',
             '<style>text{font-family:ui-monospace,Consolas,monospace;fill:#242926}.small{font-size:12px}.label{font-size:13px}</style>',
             '<text x="30" y="37" font-size="24" font-weight="700">WINDOW COURIER / OBSERVED EVENTS</text>',
             f'<text x="30" y="61" class="small">{stats["input_bytes"]} source bytes · {stats["sequence_wraps"]} seq wraps · {stats["retransmissions"]} retransmits · {escape(stats["termination"])}</text>',
             '<text x="30" y="90" class="small">TICK / EVENT</text><text x="270" y="90" class="label">SENDER</text><text x="760" y="90" class="label">RECEIVER</text>',
             f'<path d="M300 105V{height-55} M800 105V{height-55}" stroke="#8c9690" stroke-width="1"/>',
             '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="context-stroke"/></marker></defs>']
    for event in selected:
        y = positions[event["id"]]
        tx = event["tx"]
        origin_y, send = origins[tx]
        start_x, end_x = (300, 800) if send["kind"] != "ACK" else (800, 300)
        color = "#1a716c" if send["kind"] == "DATA" else "#a16325" if send["kind"] == "ACK" else "#45444f"
        parts.append(f'<text x="30" y="{y+4}" class="small">{event["at"]:6d} / {event["id"]:5d}</text>')
        if event["event"] == "transmit":
            parts.append(f'<circle cx="{start_x}" cy="{y}" r="3.5" fill="{color}"/>')
            parts.append(f'<text x="835" y="{y+4}" class="small">tx {tx}: {send["kind"]} e{send["epoch"]}:s{send["seq"]}</text>')
        elif event["event"] == "arrival":
            if event.get("corrupted"):
                color = "#b83831"
            parts.append(f'<path d="M{start_x} {origin_y}L{end_x} {y}" fill="none" stroke="{color}" stroke-width="1.6" opacity="0.8" marker-end="url(#arrow)"/>')
            suffix = " CRC fault" if event.get("corrupted") else ""
            parts.append(f'<text x="835" y="{y+4}" class="small">arrive tx {tx}.{event["copy"]}{suffix}</text>')
        else:
            parts.append(f'<path d="M{start_x} {origin_y}L550 {y}" stroke="#b83831" stroke-dasharray="4 4" fill="none"/>')
            parts.append(f'<text x="546" y="{y+4}" fill="#b83831">×</text>')
            parts.append(f'<text x="835" y="{y+4}" class="small">tx {tx}: {escape(event["event"])}</text>')
    parts.append(f'<text x="30" y="{height-20}" class="small">First {len(sends)} transmissions. Event-order vertical scale, not a time-proportional or browser screenshot.</text></svg>')
    return "\n".join(parts) + "\n"

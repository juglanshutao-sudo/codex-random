"""Render a standalone annual freeze calendar from the auditable annual rows."""
import calendar
from datetime import date
from xml.sax.saxutils import escape


def calendar_svg(station, rows, summary):
    width, y0, line_height = 1190, 185, 28
    height = y0 + line_height*len(rows) + 45
    x0, x1 = 90, 586

    def at(d):
        # Identical month/days share a column even in leap years.
        offset = (date(2000,d.month,d.day)-date(2000,1,1)).days
        return x0 + offset/365*(x1-x0)

    def label(x,y,txt,size=14,weight="normal",color="#233d36"):
        return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">'
                f'{escape(str(txt))}</text>')

    palette = {"clear":"#267453", "freeze":"#975125", "unknown":"#695d7d", "not_applicable":"#545854"}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
             f'<title>{escape(station)} historical freeze calendar</title>',
             '<desc>Each row gives the summer freeze-free interval and planting-window result. Hatching marks the planting window.</desc>',
             '<defs><pattern id="band" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 6L6 0" stroke="#d5e3d5"/></pattern></defs>',
             '<rect width="100%" height="100%" fill="#fafbf6"/><g font-family="system-ui,sans-serif">',
             label(28,40,"Historical freeze calendar",29,"bold"),
             label(28,70,f'{station}   ·   TMIN ≤ {summary["threshold_c"]} °C   ·   {rows[0]["year"]}–{rows[-1]["year"]}',17),
             label(28,99,f'Planting window {summary["start_md"]} to {summary["end_md"]}    |    {summary["clear"]} clear, {summary["freeze"]} froze, {summary["unknown"]} unknown, {summary["not_applicable"]} N/A',16),
             '<a href="years.csv">'+label(28,125,"Annual data · years.csv",13,"bold","#255c75")+'</a>',
             '<a href="daily.csv">'+label(230,125,"Daily data · daily.csv",13,"bold","#255c75")+'</a>',
             label(28,159,"Year",14,"bold"),label(615,159,"Last spring",14,"bold"),label(729,159,"First autumn",14,"bold"),
             label(858,159,"Clear days",14,"bold"),label(967,159,"Window",14,"bold"),label(1045,159,"1st window freeze",14,"bold")]
    top = y0-17
    bottom = y0+line_height*(len(rows)-1)+7
    band_start = at(date.fromisoformat("2000-"+summary["start_md"]))
    band_end = at(date.fromisoformat("2000-"+summary["end_md"]))
    parts.append(f'<rect x="{band_start:.1f}" y="{top}" width="{max(2,band_end-band_start):.1f}" height="{bottom-top}" fill="url(#band)"/>')
    for month in range(1,13):
        x = at(date(2000,month,1))
        parts.append(f'<path d="M{x:.1f} {top}V{bottom}" stroke="#dce6df"/>')
        parts.append(label(round(x),159,calendar.month_abbr[month],12))
    for i,row in enumerate(rows):
        y = y0+i*line_height
        parts.append(f'<path d="M28 {y+8}H1162" stroke="#dfe6de"/>')
        left,right = row["observed_last_spring"],row["observed_first_autumn"]
        if row["freeze_free_days"]:
            lo,hi = at(left) if left else x0, at(right) if right else x1
            parts.append(f'<path d="M{lo:.1f} {y-4}H{hi:.1f}" stroke="#527c5f" stroke-width="4"/>')
        bounds = []
        for day,status in [(left,row["spring_status"]),(right,row["autumn_status"])]:
            if day and status == "confirmed":
                parts.append(f'<circle cx="{at(day):.1f}" cy="{y-4}" r="4" fill="#254c38"/>')
            bounds.append(day.isoformat()[5:] if status == "confirmed" else ("none" if status=="none" else "?"))
        year = row["year"]
        witness = row["first_window_freeze"]
        first_freeze = (f'<a href="evidence.html#d-{witness}">'+label(1045,y,witness.isoformat()[5:],14,"bold","#255c75")+'</a>'
                        if witness else label(1045,y,"—"))
        parts.extend([f'<a href="evidence.html#y-{year}">'+label(28,y,year,14,"bold","#255c75")+'</a>',
                      label(615,y,bounds[0]),label(729,y,bounds[1]),
                      label(858,y,row["freeze_free_days"] if row["freeze_free_days"] is not None else "?"),
                      label(967,y,{"clear":"Clear","freeze":"Froze","unknown":"Unknown","not_applicable":"N/A"}[row["window_status"]],14,
                            "bold",palette[row["window_status"]]), first_freeze])
    parts.append(label(28,height-17,"Line = within-year clear span    ·    Dots = confirmed freeze dates    ·    Hatching = planting window    ·    ? = incomplete evidence",13))
    parts.append("</g></svg>")
    return "\n".join(parts)+"\n"


def year_evidence(row, audit):
    """Keep witnesses for the verdict, including every window gap and freeze."""
    year = row["year"]
    reasons = {}
    def add(day, role):
        if day:
            reasons.setdefault(day, []).append(role)
    add(row["observed_last_spring"], "Observed last spring freeze · "+row["spring_status"])
    add(row["observed_first_autumn"], "Observed first autumn freeze · "+row["autumn_status"])
    valid_window = [entry for entry in audit if entry["in_window"] and entry["day_state"]!="unknown"]
    if valid_window:
        add(min(valid_window,key=lambda entry:entry["tmin_c"])["date"], "Coldest measured window day")
    for entry in audit:
        if entry["in_window"] and entry["day_state"] in ("freeze","unknown"):
            add(entry["date"], "Window "+entry["day_state"])
    section = [f'<section id="y-{year}"><h2>{year} · {row["window_status"].replace("_"," ")}</h2>',
               f'<p>Last spring freeze: {row["observed_last_spring"] or "—"} ({row["spring_status"]}). '
               f'First autumn freeze: {row["observed_first_autumn"] or "—"} ({row["autumn_status"]}).</p>',
               f'<p>Window days: {row["window_days"]}. Warm: {row["window_warm"]}. Frozen: {row["window_freezes"]}. '
               f'Unknown: {row["window_unknown"]}. Decision: {row["reason"]}.</p>']
    if row["first_window_freeze"]:
        day = row["first_window_freeze"]
        section.append(f'<p><a href="#d-{day}">First freeze inside the planting window · {day}</a></p>')
    if reasons:
        section.append('<div class="table"><table><thead><tr><th>Date</th><th>TMIN (°C)</th><th>Quality / flag</th><th>Evidence</th></tr></thead><tbody>')
        for entry in audit:
            day = entry["date"]
            if day not in reasons:
                continue
            temp = entry["tmin_c"] if entry["tmin_c"] is not None else "—"
            flag = " / "+escape(entry["qflag"]) if entry["qflag"] else ""
            section.append(f'<tr id="d-{day}"><th scope="row">{day}</th><td>{temp}</td>'
                           f'<td>{entry["quality"]}{flag}</td><td>{" · ".join(reasons[day])}</td></tr>')
        section.append('</tbody></table></div>')
    section.append('</section>')
    return "".join(section)


def evidence_page(summary, chapters):
    css = """body{max-width:62rem;margin:2rem auto;padding:0 1rem;color:#203d33;background:#fafbf6;
font:1rem/1.5 system-ui,sans-serif}h1{line-height:1.15}h2{margin-bottom:.3rem}
section{border-top:1px solid #a6bbab;padding:1rem 0 2rem}p{margin:.4rem 0}
.table{overflow-x:auto}table{margin:1rem 0;border-collapse:collapse;width:100%}
th,td{text-align:left;padding:.45rem .65rem;border-bottom:1px solid #d7e2d9}a{color:#165674}
:target{outline:2px solid #a55d1d;outline-offset:2px}"""

    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Freeze evidence · {escape(summary["station"])}</title><style>{css}</style><main>'
            f'<h1>Annual freeze evidence</h1><p>{escape(summary["station"])} · TMIN ≤ {escape(summary["threshold_c"])} °C · '
            f'{summary["start_md"]} to {summary["end_md"]}</p><p><a href="calendar.svg">Calendar</a> · '
            '<a href="years.csv">Annual data (CSV)</a> · <a href="daily.csv">Complete daily observations (CSV)</a></p>'
            + "".join(chapters) + "</main></html>\n")

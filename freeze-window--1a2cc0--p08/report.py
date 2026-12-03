"""Render a standalone annual freeze calendar from the auditable annual rows."""
import calendar
from datetime import date
from xml.sax.saxutils import escape


def calendar_svg(station, rows, summary):
    width, y0, line_height = 1080, 173, 27
    height = y0 + line_height*len(rows) + 45
    x0, x1 = 95, 665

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
             label(28,146,"Year",14,"bold"),label(695,146,"Last / first freeze",14,"bold"),
             label(845,146,"Clear days",14,"bold"),label(955,146,"Window",14,"bold")]
    top = y0-17
    bottom = y0+line_height*(len(rows)-1)+7
    band_start = at(date.fromisoformat("2000-"+summary["start_md"]))
    band_end = at(date.fromisoformat("2000-"+summary["end_md"]))
    parts.append(f'<rect x="{band_start:.1f}" y="{top}" width="{max(2,band_end-band_start):.1f}" height="{bottom-top}" fill="url(#band)"/>')
    for month in range(1,13):
        x = at(date(2000,month,1))
        parts.append(f'<path d="M{x:.1f} {top}V{bottom}" stroke="#dce6df"/>')
        parts.append(label(round(x),146,calendar.month_abbr[month],12))
    for i,row in enumerate(rows):
        y = y0+i*line_height
        left,right = row["observed_last_spring"],row["observed_first_autumn"]
        if row["freeze_free_days"]:
            lo,hi = at(left) if left else x0, at(right) if right else x1
            parts.append(f'<path d="M{lo:.1f} {y-4}H{hi:.1f}" stroke="#527c5f" stroke-width="4"/>')
        bounds = []
        for day,status in [(left,row["spring_status"]),(right,row["autumn_status"])]:
            if day and status == "confirmed":
                parts.append(f'<circle cx="{at(day):.1f}" cy="{y-4}" r="4" fill="#254c38"/>')
            bounds.append(day.isoformat()[5:] if status == "confirmed" else ("none" if status=="none" else "?"))
        parts.extend([label(28,y,row["year"],14,"bold"), label(695,y," / ".join(bounds)),
                      label(845,y,row["freeze_free_days"] if row["freeze_free_days"] is not None else "?"),
                      label(955,y,{"clear":"Clear","freeze":"Froze","unknown":"Unknown","not_applicable":"N/A"}[row["window_status"]],14,
                            "bold",palette[row["window_status"]])])
    parts.append(label(28,height-17,"Line = within-year clear span    ·    Dots = confirmed freeze dates    ·    Hatching = planting window    ·    ? = incomplete evidence",13))
    parts.append("</g></svg>")
    return "\n".join(parts)+"\n"

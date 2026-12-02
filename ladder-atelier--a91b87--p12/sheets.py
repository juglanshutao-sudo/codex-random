"""Generate offline print sheets. Only the answer sheet receives actual routes."""
from html import escape


STYLE = """
@page { margin: 16mm; }
* { box-sizing: border-box }
body { max-width: 44rem; margin: 2.5rem auto; padding: 0 1rem; color: #1b292a;
       font: 1rem/1.55 system-ui, sans-serif }
h1 { font: bold 2.3rem/1.15 Georgia, serif; margin: .2em 0 .55em; overflow-wrap:anywhere }
header { border-bottom: 3px double currentColor; padding-bottom: .65rem }
header p { margin: 0; font-weight: 650; }
h2 { font: bold 1.25rem Georgia, serif; margin-top: 1.5rem; break-after: avoid }
ol { padding-left: 2.3rem }
li { padding: .22rem .65rem; break-inside: avoid }
.rung { display:inline-block; min-width:min(15em,100%); min-height:1.6em;
        border-bottom:1px solid #687474; font: bold 1.1rem/1.6 monospace;
        letter-spacing:.23em; overflow-wrap:anywhere }
.bank { font: 1rem/1.9 monospace; word-spacing:.5em; overflow-wrap:anywhere }
.route { line-height:2; font-weight:600; overflow-wrap:anywhere }
@media print { body { max-width:none; margin:0; padding:0 } }
"""


def render(project, result, answer):
    title = escape(project["title"])
    label = "Answer key" if answer else "Puzzle sheet"
    steps = result["steps"]
    moves = f"{steps} move" if steps == 1 else f"{steps} moves"
    if answer:
        routes = []
        for index, route in enumerate(result["witnesses"], 1):
            routes.append(f'<h2>Route {index}</h2><p class="route">' +
                          " → ".join(map(escape, route)) + "</p>")
        body = (f'<p>Shortest length: {moves}. '
                f'Number of shortest routes in this word bank: {result["count"]}.</p>' +
                "".join(routes))
        if result["count"] > 2:
            body += "<p>Two shortest routes are shown. Accept any shortest route in the bank.</p>"
    else:
        blocked = set(project["blocked"])
        bank = sorted(w for w in project["words"]
                      if len(w) == len(project["start"]) and w not in blocked)
        rungs = [project["start"]] + [""] * (steps - 1) + [project["end"]]
        lines = "".join(f'<li><span class="rung">{escape(word)}</span></li>' for word in rungs)
        body = (f"<p>Change exactly one letter per move. Use words from the bank below. "
                f"Reach {escape(project['end'])} in {moves}.</p>"
                f"<ol>{lines}</ol><h2>Word bank</h2>"
                f'<p class="bank">{" · ".join(map(escape, bank))}</p>')
    return (f'<!doctype html>\n<html lang="en"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title} | {label}</title><style>{STYLE}</style>'
            f'<body><header><p>{label}</p><h1>{title}</h1></header><main>{body}</main></body></html>\n')

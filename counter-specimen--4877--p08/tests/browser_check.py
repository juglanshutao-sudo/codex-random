"""Compare real Chromium ListMarker accessibility nodes with the CLI's full strings."""
import argparse
import html
import json
from pathlib import Path
import shutil
import subprocess
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'examples/press.json'
CASES = {
    'cs-plate': '-2,0,1,4,5', 'cs-folio': '-14,-1,0,1,14',
    'cs-note': '1,3,4,9,10', 'cs-appendix': '0,1,4,5,21',
    'cs-station': '-2,-1,0,1,5', 'cs-tally': '-1,0,4,14,15',
}


def run(file, style, selection, fmt):
    return subprocess.check_output(['node', ROOT / 'counter.mjs', file, style, selection, fmt], text=True)


def joined(values):
    return ', '.join(map(str, values))


def proof_section(style, result):
    rows = result['rows']
    labels = {i: [] for i in range(1,len(rows)+1)}
    notes = []
    for group in result['collisions']:
        for pos in group['positions']:
            labels[pos].append(group['id'])
        notes.append(f"<b>{group['id']}</b> Identical marker for values {joined(group['values'])}.")
    for group in result['canonicalGroups']:
        detail = []
        for variant in group['variants']:
            for pos in variant['positions']:
                labels[pos].append(group['id'])
            codepoints = ' '.join(variant['codepoints'])
            detail.append(f"Values {joined(variant['values'])}: <code>{codepoints}</code>")
        notes.append(f"<b>{group['id']}</b> Same NFC, different source sequences.<br>"+'<br>'.join(detail))
    for group in result['repeatedRequests']:
        for sequence, pos in enumerate(group['positions'], 1):
            labels[pos].append(f"request {sequence}/{len(group['positions'])}")
    items = []
    for pos, row in enumerate(rows, 1):
        tag = ' · '.join(labels[pos])
        badge = f' <small>{html.escape(tag)}</small>' if tag else ''
        items.append(f'<li value="{row["value"]}"><span>value {row["value"]}</span>{badge}</li>')
    foot = ''.join(f'<p>{line}</p>' for line in notes)
    style = html.escape(style)
    return f'<section><h2>{style}</h2><ol style="list-style-type:{style}">{"".join(items)}</ol><aside>{foot}</aside></section>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('family', nargs='?', type=Path)
    parser.add_argument('style', nargs='?')
    parser.add_argument('values', nargs='?', help='use -- before filenames if the values begin with a dash')
    parser.add_argument('--pdf', type=Path, help='write actual printed specimen here')
    opts = parser.parse_args()
    if opts.family is not None and not (opts.style and opts.values):
        parser.error('custom run requires FAMILY STYLE VALUES')
    cases = {opts.style: opts.values} if opts.family else CASES
    file = opts.family or DEFAULT
    style, selection = next(iter(cases.items()))
    css = run(file, style, selection, '--css')
    expected, blocks = [], []
    for style, selection in cases.items():
        result = json.loads(run(file, style, selection, '--audit'))
        expected.extend(result['rows'])
        blocks.append(proof_section(style, result))
    layout = """
      @page {size:A4; margin:18mm} * {box-sizing:border-box}
      body {font-family:'DejaVu Sans',sans-serif;color:#21312e;margin:0}
      h1 {font:normal 35pt Georgia,serif;margin:0 0 2mm}
      header {border-bottom:2px solid #254c45;padding:0 0 5mm}
      header p {font:10pt monospace;margin:0;color:#4b605a}
      main {display:grid;grid-template-columns:1fr 1fr;gap:7mm 12mm;padding-top:6mm}
      section {break-inside:avoid;min-width:0} h2 {font:600 11pt monospace;color:#126454;margin:0;padding-bottom:2mm;border-bottom:1px solid #a8beb4}
      ol {padding:0; margin:2mm 0;list-style-position:inside}
      li {font:14pt 'DejaVu Sans','Noto Sans CJK SC',sans-serif;line-height:1.55;overflow-wrap:anywhere}
      li span {font:9pt monospace;color:#64746c}
      main:has(> section:only-child) {grid-template-columns:1fr}
      small {font:8pt monospace;background:#e1ede5;color:#204536;padding:1pt 3pt}
      aside p {font:9pt/1.45 sans-serif;border-inline-start:2px solid #62846c;padding-inline-start:5pt}
    """
    title = html.escape('Counter specimen — '+file.name+(' — '+opts.style if opts.style else ''))
    page_html = ('<!doctype html><html lang=en><meta charset=utf-8><title>'+title+'</title><style>'+layout+css+'</style>'
                 '<header><h1>Counter specimen</h1><p>Native list markers &nbsp; / &nbsp; '+html.escape(file.name)+'</p></header>'
                 '<main>'+''.join(blocks)+'</main></html>')
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--disable-dev-shm-usage'])
        page = browser.new_page()
        page.set_content(page_html)
        page.evaluate('document.fonts.ready')
        tree = page.context.new_cdp_session(page).send('Accessibility.getFullAXTree')['nodes']
        actual = [node['name']['value'] for node in tree if node['role']['value']=='ListMarker']
        if opts.pdf:
            page.pdf(path=opts.pdf, print_background=True, prefer_css_page_size=True)
        version = browser.version
        browser.close()
    # The implicit list order in Chromium's accessibility tree follows breadth-first
    # traversal. All six fixture lists have the same nesting depth.
    if len(actual)!=len(expected):
        raise SystemExit(f'FAIL: {len(actual)} marker nodes for {len(expected)} input rows')
    mismatch=0
    for r, observed in zip(expected, actual):
        match = r['marker']==observed
        mismatch += not match
        print(json.dumps({'style':r['style'],'value':r['value'],'expected':r['marker'],'observed':observed,'match':match},ensure_ascii=False))
    print(f'Chromium {version}: {len(actual)-mismatch}/{len(expected)} exact ListMarker strings')
    return 1 if mismatch else 0


if __name__=='__main__':
    raise SystemExit(main())

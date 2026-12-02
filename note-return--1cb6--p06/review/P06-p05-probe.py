"""Run with first argument a pristine P06 project directory."""
from pathlib import Path
import tempfile, subprocess, sys, json
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
from examples.make_books import CH1, CH2, NOTES, contents, write
def run(label, edit):
    parts = contents(True)
    edit(parts)
    with tempfile.TemporaryDirectory() as temp:
        p = Path(temp, 'book.epub')
        write(p, parts)
        result = subprocess.run([sys.executable, '-B', str(root/'note_return.py'), str(p), '--json','--strict'], capture_output=True, text=True)
        report = json.loads(result.stdout)
        print(label, 'exit=' + str(result.returncode), [(r['source_id'],r['status']) for r in report['references']])
        if label in ('mixed-explicit','nested-foreign-return','mixed-semantics'):
            print('buoy evidence', [r['returns'] for r in report['references'] if r['source_id'] == 'buoy'])
def mix(p):
    p[NOTES] = p[NOTES].replace('Return to buoy reference</a>', 'Return to buoy reference</a><a role="doc-backlink" href="../text/harbour.xhtml#line">Return to buoy again</a>')
def nested(p):
    p[NOTES] = p[NOTES].replace('<a role="doc-backlink" href="../text/harbour.xhtml#buoy">Return to buoy reference</a>', '<aside role="doc-footnote"><a role="doc-backlink" href="../text/harbour.xhtml#buoy">Nested note return</a></aside>')
def rename(p):
    p[CH1] = p[CH1].replace('xmlns:epub=', 'xmlns:alternate=').replace('epub:type=', 'alternate:type=')
def foreign(p):
    p[CH1] = p[CH1].replace('http://www.idpf.org/2007/ops','urn:unrelated')
for pair in [('corrected',lambda p:None), ('mixed-explicit',mix),('nested-foreign-return',nested),('alternate-prefix',rename),('unrelated-namespace',foreign)]: run(*pair)

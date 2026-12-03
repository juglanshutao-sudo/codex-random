"""Review the actual frozen CLIs and exports. Run: python audit.py P13 /path/to/project."""
import argparse
import csv
import hashlib
import itertools
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.signal import periodogram

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('slot', choices=('P13', 'P14', 'P15', 'P16'))
parser.add_argument('project', type=Path)
args = parser.parse_args()
project = args.project.resolve()


def load(path):
    return json.loads(path.read_text())


def run(*command, input=None):
    return subprocess.run([str(x) for x in command], cwd=project, input=input,
                          text=True, capture_output=True, timeout=120)


def cli(module, *arguments, input=None):
    return run(sys.executable, '-B', module, *arguments, input=input)


def good(process):
    if process.returncode:
        raise ValueError(process.stderr)
    return process.stdout


def outcome(process):
    return {'exit': process.returncode, 'stdout_bytes': len(process.stdout.encode()),
            'traceback': 'Traceback' in process.stderr, 'detail': process.stderr.splitlines()[-1:]}


def p13(tmp):
    results = {}
    for name in ('harbor', 'rebate', 'blocked'):
        netpath = project / 'examples' / (name + '.json')
        network = load(netpath)
        certificate = good(cli('ship.py', netpath))
        audit = json.loads(good(cli('verify.py', netpath, '-', '--details', input=certificate)))
        arcs = network['arcs']
        costs = []
        for flow in itertools.product(*(range(a['lower'], a['upper']+1) for a in arcs)):
            balance = dict.fromkeys(network['supplies'], 0)
            for a, x in zip(arcs, flow):
                balance[a['from']] += x
                balance[a['to']] -= x
            if balance == network['supplies']:
                costs.append(sum(x * a['cost'] for x, a in zip(flow, arcs)))
        reference = min(costs) if costs else None
        assert audit.get('cost') == reference
        assert json.loads(certificate) == load(project / 'examples' / (name + '.cert.json'))
        results[name] = {'feasible_plans': len(costs), 'enumerated_minimum': reference,
                         'checked': audit['verified'], 'gap': audit.get('gap'), 'cut_deficit': audit.get('deficit')}
    results['expensive'] = outcome(cli('verify.py', 'examples/rebate.json', 'examples/rebate.expensive.json'))
    results['duplicate'] = outcome(cli('ship.py', '-', input='{"arcs":[],"supplies":{"A":0,"A":1}}'))
    results['isolated'] = json.loads(good(cli('ship.py', '-', input='{"supplies":{"孤港":0},"arcs":[]}')))
    results['imbalance'] = json.loads(good(cli('ship.py', '-', input='{"supplies":{"港":-1},"arcs":[]}')))
    n = 10**2200
    data = {'supplies': {'A': 0}, 'arcs': [{'id': 'fixed', 'from': 'A', 'to': 'A', 'cost': n, 'upper': n, 'lower': n}]}
    raw = cli('ship.py', '-', input=json.dumps(data))
    results['large_fixed_contract'] = outcome(raw)
    try:
        json.loads(raw.stdout, parse_int=str)
        results['large_fixed_contract']['parseable'] = True
    except ValueError:
        results['large_fixed_contract']['parseable'] = False
    return results


def p14(tmp):
    recipe = 'examples/faultline.json'
    take = tmp / 'take'
    search = json.loads(good(cli('quarry.py', 'search', recipe)))
    good(cli('quarry.py', 'compose', recipe, take, '--pick', '6'))
    report = json.loads(good(cli('quarry.py', 'verify', take)))
    bundled = project / 'examples/faultline'
    matches = {p.name: p.read_bytes() == (bundled / p.name).read_bytes() for p in take.iterdir()}
    score = load(take / 'score.json')
    with wave.open(str(take / 'duet.wav')) as w:
        rate = w.getframerate()
        channels = w.getnchannels()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, channels).astype(float) / 32768
    # Read both voices directly from the stereo file and identify the dominant
    # periodogram peak in each interior note window (no program decoder).
    parts = [(3*pcm[:, 0] - pcm[:, 1])/2, (3*pcm[:, 1] - pcm[:, 0])/2]
    factor = score['tempo_us'] * rate / (1e6*score['ppq'])
    notes = []
    for note in score['notes']:
        start, duration = note['tick'] * factor, note['duration'] * factor
        ch = 0 if note['part'] == 'upper' else 1
        window = parts[ch][round(start+duration*.18):round(start+duration*.84)]
        hertz, powers = periodogram(window, rate, window='hann', nfft=32768)
        hz = hertz[np.argmax(powers)]
        notes.append(round(69+12*np.log2(hz/440)) == note['midi'])
    assert all(notes)
    lower_first = min(note['tick'] for note in score['notes'] if note['part']=='lower')*factor/rate
    spec = load(take / 'recipe.json')
    variants = {}
    for name, key, value in [('entry', 'entry', 16), ('rhythm', 'rhythm', [8])]:
        modified = json.loads(json.dumps(spec))
        modified['sections'][0][key] = value
        (take/'recipe.json').write_text(json.dumps(modified))
        variants[name] = outcome(cli('quarry.py', 'verify', take))
    (take/'recipe.json').write_text(json.dumps(spec))
    picked = score['candidate']
    score['candidate'] = 1 if picked != 1 else 2
    (take/'score.json').write_text(json.dumps(score))
    variants['different_candidate_number'] = outcome(cli('quarry.py', 'verify', take))
    (take/'score.json').write_bytes((bundled/'score.json').read_bytes())
    (take/'search.json').unlink()
    variants['missing_search'] = outcome(cli('quarry.py', 'verify', take))
    spec['budget'] = 1
    (tmp/'budget.json').write_text(json.dumps(spec))
    stop = json.loads(good(cli('quarry.py', 'search', tmp/'budget.json')))
    return {'candidates':len(search['candidates']), 'chosen':picked, 'same_as_bundle':matches,
            'seconds':len(pcm)/rate,'channels':channels,'rate':rate,
            'stereo_rms':[round(float(x),5) for x in np.sqrt(np.mean(pcm**2,axis=0))],
            'first_lower_seconds':lower_first,'spectral_matches':sum(bool(x) for x in notes),
            'published_note_count':report['midi_notes'], 'mutations':variants, 'budget_one':stop['status'],
            'pick_zero':outcome(cli('quarry.py','compose',recipe,tmp/'bad','--pick','0'))}


def newick(s):
    tokens = iter(re.findall(r"'(?:[^']|'')*'|[(),;]",s))
    edges, labels = [], {}
    def walk(token):
        vertex = len(labels)
        labels[vertex] = None if token == '(' else token[1:-1].replace("''", "'")
        if token == '(':
            while True:
                edges.append((vertex,walk(next(tokens))))
                delimiter = next(tokens)
                if delimiter == ')':
                    break
                assert delimiter == ','
        return vertex
    walk(next(tokens))
    assert list(tokens) == [';']
    return edges, labels


def p15(tmp):
    file = project / 'examples/river-ferry.csv'
    r = json.loads(good(cli('bough.py', file, '-f', 'json')))
    exported = good(cli('bough.py', file, '-f', 'newick')).splitlines()
    rows = list(csv.reader(file.open()))
    costs = []
    for tree in r['trees']:
        edges, labels = newick(tree['newick'])
        inner = [node for node, label in labels.items() if label is None]
        actual = []
        for site in rows[1:]:
            cell = dict(zip(rows[0][1:],site[1:]))
            alphabet = sorted({x for value in cell.values() if value!='?' for x in value.split('|')}) or ['?']
            def changes(assigned):
                cost = 0
                for u, v in edges:
                    if labels[v] is None:
                        cost += assigned[u] != assigned[v]
                    elif cell[labels[v]] != '?':
                        cost += assigned[u] not in cell[labels[v]].split('|')
                return cost
            actual.append(min(changes(dict(zip(inner,combo))) for combo in itertools.product(alphabet,repeat=len(inner))))
        assert actual == tree['site_costs']
        costs.append(actual)
    best = min(map(sum,costs))
    winners = [t for t in r['trees'] if sum(t['site_costs'])==best]
    assert exported == [t['newick'] for t in winners]
    for i, omit in enumerate(r['leave_one_out']):
        reduced = [sum(c)-c[i] for c in costs]
        assert omit['trees'] == [t['id'] for t, v in zip(r['trees'], reduced) if v == min(reduced)]
    report = good(cli('bough.py', file))
    seven = json.loads(good(cli('bough.py','-','-f','json',input='site,A,B,C,D,E,F,G\nmissing,?,?,?,?,?,?,?\n')))
    testnames = "site,A''B,A_B,A B,木\nx,p,p,q,q\n"
    escaped = good(cli('bough.py','-','-f','newick',input=testnames))
    labels = newick(escaped)[1]
    return {'rows_by_trees_checked':len(costs)*len(rows[1:]), 'best':best, 'newick':exported,
            'newick_labels_roundtrip':sorted(s for s in labels.values() if s is not None),
            'winners':[t['id'] for t in winners], 'omitted_winners':[x['trees'] for x in r['leave_one_out']],
            'matrix_hash_matches':r['input_sha256']==hashlib.sha256(file.read_bytes()).hexdigest(),
            'has_variant_words':{x:x in report for x in ('埠','津','客','人')}, 'all_missing_seven': [seven['tree_count'],len(seven['optimal']),seven['best_score'],len(seven['strict'])],
            'invalid_cell':outcome(cli('bough.py','-',input='site,A,B,C\na,x,y|?,z\n'))}


def p16(tmp):
    good(cli('contour.py','bake','examples/keel.json',tmp/'cast','--size','48','--proof','48'))
    meta = load(tmp/'cast/field.json')
    x0,y0,span = meta['viewport']
    output = tmp/'out.png'
    good(cli('contour.py','render',tmp/'cast/field.json',output,'--size','48'))
    assert output.read_bytes() == (project/'demo/keel/rebuilt-48.png').read_bytes()
    results = []
    for size in (12,24,48,96):
        array = np.array(Image.open(project / f'demo/field-{size}.png'),dtype=float)
        def decoded(x,y):
            xx, yy = np.broadcast_arrays(x,y)
            coords = np.stack(((1-(yy-y0)/span)*size-.5,(xx-x0)/span*size-.5))
            return (map_coordinates(array,coords,order=1,mode='nearest')/255-.5)*2*meta['half_range']
        px=np.arange(45,59.001,.05)
        py=np.arange(65,96.001,.05)
        mask=decoded(px[None,:],py[:,None])>=0
        window=decoded(np.linspace(71.5,76.5,501)[None,:],np.linspace(13.5,18.5,501)[:,None])
        results.append({'size':size,'hole_center':round(float(decoded([74.],[16.])[0]),5),
                        'window_min_approx':round(float(window.min()),5),
                        'tip_retreat':round(96-py[mask.any(axis=1)].max(),2)})
    mutations = {}
    for name, value in [('row_order','bottom-up'),('signed_inside','negative'),('linear_data',False),('height',4)]:
        bad = dict(meta, **{name:value})
        (tmp/'cast/bad.json').write_text(json.dumps(bad))
        dest = tmp/(name+'.png')
        q = cli('contour.py','render',tmp/'cast/bad.json',dest,'--size','48')
        mutations[name] = outcome(q) | {'same_pixels':dest.exists() and dest.read_bytes()==output.read_bytes()}
    bow={'contours':[[['M',0,0],['L',5,5],['L',0,5],['L',5,0],['Z']]]}
    (tmp/'bow.json').write_text(json.dumps(bow))
    return {'independent_decoding':results,'fresh_render_identical':True,'mutations':mutations,
            'self_cross':outcome(cli('contour.py','bake',tmp/'bow.json',tmp/'badcast','--size','4'))}


with tempfile.TemporaryDirectory(prefix='b2cf-systems-') as td:
    values = globals()[args.slot.lower()](Path(td))
    tests = cli('-m','unittest','-q')
    if tests.returncode:
        raise RuntimeError(tests.stderr)
    print(json.dumps({'project':project.name, 'python':sys.version.split()[0],
                      'unittest':re.search(r'Ran \d+ tests?',tests.stderr)[0],'checks': values},ensure_ascii=False,indent=2))

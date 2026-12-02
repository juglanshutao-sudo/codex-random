"""Offline supervised map matching in a local Cartesian coordinate system."""
import argparse
import copy
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys
import tempfile

from fixtures import demo_data


def digest(obj):
    data = json.dumps(obj, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(data.encode()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def write(path, obj):
    """Publish a complete file atomically without replacing another revision."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf8') as f:
            json.dump(obj, f, allow_nan=False, ensure_ascii=False, indent=2)
            f.write('\n')
        os.link(tmp, path)
    finally:
        os.unlink(tmp)


def finite_pair(pair):
    if len(pair) != 2 or any(type(x) not in (float, int) or not math.isfinite(x) for x in pair):
        raise ValueError('expected two finite metre coordinates')
    return tuple(pair)


@dataclass(frozen=True)
class Candidate:
    edge: str
    pos: tuple
    offset: float
    error: float


class Network:
    def __init__(self, spec):
        self.fingerprint = digest(spec)
        self.nodes = {n:finite_pair(p) for n,p in spec['nodes'].items()}
        self.edges = dict(sorted(spec['edges'].items()))
        if not self.edges:
            raise ValueError('empty network')
        self.length = {}
        self.shortest = {a:{b:0. if a==b else math.inf for b in self.nodes} for a in self.nodes}
        for edge,(a,b) in self.edges.items():
            length = math.dist(self.nodes[a], self.nodes[b])
            if length <= 0:
                raise ValueError('zero-length edge '+edge)
            self.length[edge] = length
            self.shortest[a][b] = self.shortest[b][a] = length
        # Tiny maps: exact distances, no transition pruning or external routing service.
        for k in self.nodes:
            for a in self.nodes:
                for b in self.nodes:
                    self.shortest[a][b] = min(self.shortest[a][b], self.shortest[a][k]+self.shortest[k][b])

    def project_all(self, point):
        x,y = finite_pair((point['x'],point['y']))
        row = {}
        for edge,(a,b) in self.edges.items():
            ax,ay = self.nodes[a]
            bx,by = self.nodes[b]
            dx,dy = bx-ax, by-ay
            t = max(0., min(1., ((x-ax)*dx+(y-ay)*dy)/self.length[edge]**2))
            pos = ax+t*dx, ay+t*dy
            row[edge] = Candidate(edge,pos,t*self.length[edge],math.dist(pos,(x,y)))
        return row

    def route_distance(self, a, b):
        if a.edge == b.edge:
            return abs(a.offset-b.offset)
        (u,v),(w,z) = self.edges[a.edge], self.edges[b.edge]
        a_back, b_back = self.length[a.edge]-a.offset, self.length[b.edge]-b.offset
        return min(a.offset+self.shortest[u][w]+b.offset, a.offset+self.shortest[u][z]+b_back,
                   a_back+self.shortest[v][w]+b.offset, a_back+self.shortest[v][z]+b_back)


def observed_distance(a,b):
    return math.hypot(a['x']-b['x'],a['y']-b['y'])


def group(data, split):
    if data['format'] != 1 or data['units'] != 'm':
        raise ValueError('expected format 1 and units m')
    ids = set()
    selected = []
    for t in data['traces']:
        if not isinstance(t['id'], str) or not t['id'] or t['id'] in ids:
            raise ValueError('missing or duplicate trace id')
        if t['split'] not in ('train','test','unlabeled'):
            raise ValueError('unknown split')
        ids.add(t['id'])
        if t['split']==split:
            selected.append(t)
    if not selected:
        raise ValueError('no traces in split '+split)
    return selected


def observation_hash(trace):
    """Identify a coordinate sequence independently of labels, source names and split."""
    pairs = [finite_pair((point["x"], point["y"])) for point in trace["points"]]
    return digest([[float(value or 0).hex() for value in pair] for pair in pairs])


def fit(data):
    net = Network(data['network'])
    train = group(data, 'train')
    distances, deltas = [], []
    # Add-one smoothing keeps unseen but connected edge switches possible.
    counts = {e:{f:1 for f in net.edges} for e in net.edges}
    for t in train:
        previous = previous_p = None
        if not t['points']:
            raise ValueError('empty training trace')
        for p in t['points']:
            c = net.project_all(p)[p['label']]
            distances.append(c.error)
            if previous is not None:
                delta = abs(net.route_distance(previous,c)-observed_distance(previous_p,p))
                if not math.isfinite(delta):
                    raise ValueError('disconnected training labels in '+t['id'])
                deltas.append(delta)
                counts[previous.edge][c.edge] += 1
            previous,previous_p = c,p
    if not deltas:
        raise ValueError('training requires consecutive labeled observations')
    return {'format':2,'algorithm':'Gaussian emission / Laplace route mismatch / exact Viterbi',
            'sigma_m':max(.1, math.sqrt(statistics.mean(x*x for x in distances))),
            'edge_prob':{e:{f:n/sum(row.values()) for f,n in row.items()} for e,row in counts.items()},
            'beta_m':max(.1,statistics.mean(deltas)), 'network_hash':net.fingerprint,
            'training_observation_hashes':sorted({observation_hash(t) for t in train}),
            'train_hash':digest(train), 'train_ids':[t['id'] for t in train], 'n_emissions':len(distances),
            'n_transitions':len(deltas), 'training_source':data.get('source',{}).get('kind','unspecified'),
            'edits_hash':digest(data.get('edits',[]))}


def decode(net, points, model):
    if model.get('format',1) not in (1,2):
        raise ValueError('unsupported model format')
    if model['network_hash'] != net.fingerprint:
        raise ValueError('model network fingerprint differs')
    sigma, beta = model['sigma_m'],model['beta_m']
    if not all(math.isfinite(v) and v > 0 for v in (sigma,beta)) or not points:
        raise ValueError('need positive finite scales and at least one observation')
    candidates = [net.project_all(p) for p in points]
    emissions = [{e:c.error**2/(2*sigma**2) for e,c in row.items()} for row in candidates]
    prior = model.get('edge_prob')
    penalty = {e:{f:-math.log(prior[e][f]) if prior else 0. for f in net.edges} for e in net.edges}
    links, forward, parents = [], [emissions[0].copy()], [{}]
    for i in range(1,len(points)):
        step = observed_distance(points[i-1],points[i])
        transition = {e:{f:abs(net.route_distance(a,b)-step)/beta+penalty[e][f] for f,b in candidates[i].items()}
                      for e,a in candidates[i-1].items()}
        links.append(transition)
        row, back = {}, {}
        for f in net.edges:
            best, e = min((cost+transition[e][f],e) for e,cost in forward[-1].items())
            row[f], back[f] = best+emissions[i][f], e
        forward.append(row)
        parents.append(back)
    best_cost, last = min((cost,e) for e,cost in forward[-1].items())
    path = [last]
    for back in reversed(parents[1:]):
        path.append(back[path[-1]])
    path.reverse()
    # Suffix excludes the current emission. F_i(e)+B_i(e) is the best complete
    # trajectory forced through e. The difference is a max-marginal, not a posterior.
    suffix = {e:0. for e in net.edges}
    answer = []
    for i in reversed(range(len(points))):
        chosen = path[i]
        c = candidates[i][chosen]
        alternative = min(((cost+suffix[e],e) for e,cost in forward[i].items() if e!=chosen),
                          default=(math.inf,None))
        margin = max(0., alternative[0]-best_cost)
        nearest = min(net.edges,key=lambda e:candidates[i][e].error)
        answer.append({'index':i, 'xy_m':[points[i]['x'],points[i]['y']], 'edge':chosen, 'snap_m':list(c.pos),
                       'nearest':nearest, 'residual_m':round(c.error,5), 'alternate':alternative[1],
                       'margin_nats':round(margin,7) if math.isfinite(margin) else None,
                       'ambiguous':margin<=math.log(3), 'off_map':c.error>4*sigma})
        if i:
            suffix = {e:min(links[i-1][e][f]+emissions[i][f]+suffix[f] for f in net.edges) for e in net.edges}
    return answer[::-1]


def trace_by_id(data, trace_id):
    matches = [t for t in data['traces'] if t['id']==trace_id]
    if len(matches)!=1:
        raise ValueError('unknown or duplicate trace '+trace_id)
    return matches[0]


def correct(data, trace_id, index, label, reason):
    result = copy.deepcopy(data)
    t = trace_by_id(result,trace_id)
    if t['split']!='train' or label not in data['network']['edges'] or not reason.strip():
        raise ValueError('correction needs a training trace, valid edge and reason')
    if not 0<=index<len(t['points']):
        raise ValueError('point index out of range')
    old = t['points'][index]['label']
    if old==label:
        raise ValueError('label already matches')
    t['points'][index]['label'] = label
    result.setdefault('edits',[]).append({'trace':trace_id,'index':index,'old':old,'new':label,
                                         'reason':reason, 'parent_hash':digest(data)})
    return result


def needs_review(row):
    return (row['ambiguous'] or row['off_map'] or row['nearest']!=row['edge']
            or row.get('training_label',row['edge'])!=row['edge'])


def trace_result(trace, model, net):
    rows = decode(net,trace['points'],model)
    labels = [p['label'] for p in trace['points']]
    if any(edge not in net.edges for edge in labels):
        raise ValueError('unknown evaluation label')
    errors = [{'index':row['index'],'truth':edge,'matched':row['edge'],'nearest':row['nearest'],
               'margin_nats':row['margin_nats'],'queued':needs_review(row)}
              for row,edge in zip(rows,labels) if row['edge']!=edge]
    return {'trace':trace['id'], 'n':len(labels),
            'nearest_correct':sum(row['nearest']==edge for row,edge in zip(rows,labels)),
            'viterbi_correct':len(labels)-len(errors), 'model_errors':len(errors),
            'ambiguous':sum(row['ambiguous'] for row in rows),'queued':sum(map(needs_review,rows)),
            'errors_reviewed':sum(error['queued'] for error in errors),'errors':errors}


def evaluate(data, model):
    version = model.get('format')
    if version not in (1,2):
        raise ValueError('unsupported model format')
    train, test = group(data,'train'), group(data,'test')
    if set(model['train_ids']) & {t['id'] for t in test}:
        raise ValueError('overlapping training and evaluation ids')
    if model['train_hash'] != digest(train):
        raise ValueError('model and current training revision differ; retrain')
    known = {observation_hash(t) for t in train}
    recorded = model.get('training_observation_hashes')
    # V1 archives may omit the fingerprints. Rebuild only from the verified training revision.
    if (version==2 or recorded is not None) and recorded != sorted(known):
        raise ValueError('training coordinate fingerprint manifest missing or inconsistent')
    test_hashes = [observation_hash(t) for t in test]
    if known.intersection(test_hashes):
        raise ValueError('overlapping training and evaluation observations')
    if len(set(test_hashes))!=len(test_hashes):
        raise ValueError('duplicate evaluation observations')
    net = Network(data['network'])
    rows = [trace_result(t,model,net) for t in test]
    size = sum(r['n'] for r in rows)
    return {'holdout_check':'ids-and-observations','model_hash':digest(model),'test_hash':digest(test),'points':size,
            'nearest_accuracy':sum(r['nearest_correct'] for r in rows)/size,
            'viterbi_accuracy':sum(r['viterbi_correct'] for r in rows)/size,'traces':rows}


def match(data, model, trace_id):
    t = trace_by_id(data,trace_id)
    rows = decode(Network(data['network']), t['points'],model)
    if t['split']=='train':
        for row,p in zip(rows,t['points']):
            row['training_label']=p['label']
    return {'trace':trace_id,'source':t.get('source','unspecified'),'model_hash':digest(model),
            'network_hash':model['network_hash'],'trace_hash':digest([r['xy_m'] for r in rows]),
            'review_indices':[r['index'] for r in rows if needs_review(r)],
            'points':rows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='cmd',required=True)
    for cmd,fields in [('generate',['out']),('train',['data','out']),('match',['data','model','trace','out']),
                       ('evaluate',['data','model','out']),('correct',['data','trace','index','edge','reason','out'])]:
        parser = sub.add_parser(cmd)
        for field in fields:
            parser.add_argument(field,type=int if field=='index' else str)
    a = cli.parse_args()
    if a.cmd=='generate':
        result=demo_data()
    else:
        data=read(a.data)
        if a.cmd=='train':
            result=fit(data)
        elif a.cmd=='correct':
            result=correct(data,a.trace,a.index,a.edge,a.reason)
        elif a.cmd=='match':
            result=match(data,read(a.model),a.trace)
        else:
            result=evaluate(data,read(a.model))
    write(a.out,result)
    print(a.out)


if __name__=='__main__':
    try:
        main()
    except (ValueError,KeyError,OSError,TypeError) as exc:
        print('trail:',exc,file=sys.stderr)
        sys.exit(2)

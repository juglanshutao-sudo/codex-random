"""Whole-route holdout, paired noise stress, and a separate public-vehicle replay."""
import argparse
from itertools import groupby
import math
from pathlib import Path
import random
import statistics

from fixtures import demo_data
from trail import Network, digest, evaluate, fit, group, read, trace_result, write

# Fixed before scoring. Every sensor setting observes the same underlying walks.
HELD_OUT_ROUTES = ('abcfeg', 'hdebcf', 'gedhabc', 'dhabef', 'fcbahde', 'gebcfed')
REGIMES = [('clear',2.,0.), ('matched',5.,0.), ('noisy',10.,0.), ('drift',10.,.85)]
REPEATS = 6


def route_edges(network, route):
    index = {frozenset(ends):edge for edge,ends in network['edges'].items()}
    return tuple(index[frozenset((a,b))] for a,b in zip(route,route[1:]))


def training_routes(traces, exercise):
    routes=set()
    for t in traces:
        labels=[p['label'] for p in t['points']]
        if t['id']==exercise['trace']:
            # Recover the generator's actual route solely for the split audit.
            # Training still receives the same original annotated dataset.
            labels[exercise['index']]=exercise['verified_label']
        routes.add(tuple(k for k,_ in groupby(labels)))
    return sorted(routes)


def covered(route, train_routes):
    return any(path[i:i+len(route)] in (route,route[::-1])
               for path in train_routes for i in range(len(path)-len(route)+1))


def simulate(network, route, seed, noise_sd, rho):
    rng = random.Random(seed)
    nodes=network['nodes']
    state=[rng.gauss(0,1),rng.gauss(0,1)]
    output=[]
    for a,b,label in zip(route,route[1:],route_edges(network,route)):
        p,q=nodes[a],nodes[b]
        samples=max(2,round(math.dist(p,q)/rng.uniform(6,10)))
        for k in range(samples):
            offset=(k+rng.uniform(.12,.88))/samples
            state=[rho*v+math.sqrt(1-rho**2)*rng.gauss(0,1) for v in state]
            xy=[round(lo+offset*(hi-lo)+noise_sd*err,3) for lo,hi,err in zip(p,q,state)]
            output.append({'x':xy[0],'y':xy[1],'label':label})
    return output


def summarize(rows):
    def total(key):
        return sum(row[key] for row in rows)
    n,errors,queued,found=map(total,('n','model_errors','queued','errors_reviewed'))
    deltas=[r['viterbi_correct']-r['nearest_correct'] for r in rows]
    return {'traces':len(rows),'points':n,'nearest_correct':total('nearest_correct'),
            'model_correct':n-errors,'nearest_accuracy':total('nearest_correct')/n,
            'model_accuracy':1-errors/n,'median_trace_accuracy':statistics.median(r['viterbi_correct']/r['n'] for r in rows),
            'improved':sum(v>0 for v in deltas),'worsened':sum(v<0 for v in deltas),
            'tied':sum(v==0 for v in deltas),'model_errors':errors,'queued':queued,'errors_reviewed':found,
            'error_recall':found/errors if errors else None,'review_fraction':queued/n,
            'unreviewed_accuracy':1-(errors-found)/(n-queued) if n>queued else None}


def run(out):
    base=demo_data()
    train=group(base,'train')
    templates=training_routes(train,base['source']['annotation_exercise'])
    model=fit(base)
    net=base['network']
    routes=[route_edges(net,route) for route in HELD_OUT_ROUTES]
    if any(covered(route,templates) for route in routes) or len({min(r,r[::-1]) for r in routes})!=len(routes):
        raise ValueError('test templates overlap training or each other')
    out=Path(out)
    write(out/'synthetic-model.json',model)
    regimes=[]
    for name,sigma,rho in REGIMES:
        traces=[]
        for route_no,route in enumerate(HELD_OUT_ROUTES):
            for repeat in range(REPEATS):
                seed=901301+100*route_no+repeat
                traces.append({'id':f'{name}-{route}-{repeat}','source':'paired synthetic walk',
                               'split':'test','route':route,'seed':seed,'points':simulate(net,route,seed,sigma,rho)})
        data=dict(base,traces=train+traces)
        evaluation=evaluate(data,model)
        for result,trace in zip(evaluation['traces'],traces):
            result.update(route=trace['route'],seed=trace['seed'])
        write(out/(name+'-traces.json'),evaluation)
        regimes.append(dict(name=name,noise_sd_m=sigma,lag_one_correlation=rho,test_hash=evaluation['test_hash'],
                            **summarize(evaluation['traces'])))
    write(out/'synthetic-summary.json',{'kind':'synthetic','model_hash':digest(model),
          'train_route_edge_sequences':templates,'held_out_node_sequences':HELD_OUT_ROUTES,
          'held_out_edge_sequences':routes,'split_rule':'no complete test route or its reverse occurs inside any train route',
          'training_noise_sd_m':5.,'training_traces':len(train),'paired_seed_start':901301,
          'replicates_per_route':REPEATS,'regimes':regimes})
    # Learned edge identities do not transfer between maps. Transfer just two
    # scalar likelihood parameters to the public geometry, with a uniform edge prior.
    public=read(Path(__file__).with_name('examples')/'public-drive.json')
    public_net=Network(public['network'])
    real_model=fit(public)
    transfer={'format':2,'network_hash':public_net.fingerprint,'sigma_m':model['sigma_m'],'beta_m':model['beta_m']}
    real_results=evaluate(public,real_model)
    transfer_rows=[trace_result(t,transfer,public_net) for t in group(public,'test')]
    write(out/'public-transfer.json',{'kind':'public vehicle GNSS, proxy labels','source':public['source'],
          'train_drive':'public-drive-02','test_drives':[r['trace'] for r in transfer_rows],
          'geometry_survey':'trajectory_01','local_training_model':real_model,
          'local_result':summarize(real_results['traces']),'local_traces':real_results['traces'],
          'transfer_parameters':{'source_model_hash':digest(model),'target_network_hash':public_net.fingerprint,
                                 'sigma_m':transfer['sigma_m'],'beta_m':transfer['beta_m'],'edge_prior':'uniform'},
          'transfer_result':summarize(transfer_rows),'transfer_traces':transfer_rows})


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out')
    run(cli.parse_args().out)

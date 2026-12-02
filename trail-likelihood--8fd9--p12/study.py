"""Run the independent synthetic holdout, ablation and correction experiment."""
import argparse
from pathlib import Path
from trail import correct, digest, evaluate, fit, match, read, write
from fixtures import demo_data


def independent_data():
    base=demo_data()
    train=[t for t in base['traces'] if t['split']=='train']
    tests=[]
    # Prespecified fresh noise realizations; route templates are shared with training.
    for seed in [81001,82001,83001,84001]:
        for t in demo_data(seed)['traces']:
            if t['split']=='test':
                t['id']=f"{seed}-{t['id']}"
                tests.append(t)
    return dict(base,traces=train+tests)


def run(directory):
    out=Path(directory)
    d=independent_data()
    model=fit(d)
    edit=d['source']['annotation_exercise']
    revised=correct(d,edit['trace'],edit['index'],edit['verified_label'],'核对模拟器路线 h-a-b，纠正练习标签')
    revised_model=fit(revised)
    write(out/'model-original.json',model)
    write(out/'model-revised.json',revised_model)
    write(out/'corrections.json',revised['edits'])
    estimates={}
    for name,source,m in [('original',d,model),('revised',revised,read(out/'model-revised.json')),
                          ('no-edge-prior',d,{k:v for k,v in model.items() if k!='edge_prob'})]:
        report=evaluate(source,m)
        write(out/(name+'.json'),report)
        estimates[name]={k:report[k] for k in ['model_hash','test_hash','points','nearest_accuracy','viterbi_accuracy']}
        estimates[name]['ambiguous']=sum(t['ambiguous'] for t in report['traces'])
        estimates[name]['traces_improved']=sum(t['viterbi_correct']>t['nearest_correct'] for t in report['traces'])
        estimates[name]['traces_worsened']=sum(t['viterbi_correct']<t['nearest_correct'] for t in report['traces'])
    write(out/'sample-match.json',match(d,model,'81001-test-000'))
    write(out/'summary.json',{'kind':'synthetic','train_traces':24,'test_traces':72,
                              'holdout_seeds':[81001,82001,83001,84001],
                              'data_hash':digest(d),'results':estimates})


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out')
    run(cli.parse_args().out)

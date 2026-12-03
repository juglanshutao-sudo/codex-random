"""Cross-check a separating context for every pair of raw day-two forms."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from game import Arena, Budget
from oracle import difference_tree
from verify import cli, day_two


def exercise_cli():
    records = []
    for g,h,relation,context,classes in (
        ('1','2','<','-1','PL'),('2','1','>','-2','PR'),
        ('*','0','||','*','PN'),('{0,1|}','2','=',None,None)):
        report=cli('compare',g,h)
        assert report['relation']==relation
        assert report.get('context')==context
        if context is None:
            assert report['witness']['status']=='equivalent'
        else:
            assert report['witness']=={'source':'negative_G','status':'separated'}
            assert ''.join(report['games'][k]['outcome'] for k in ('G+C','H+C'))==classes
            for original,key in ((g,'G+C'),(h,'H+C')):
                replay=cli('compare',f'({original})+({context})',report['games'][key]['canonical'])
                assert all(replay['leq'].values())
        records.append([g,h,relation,context,classes])
    assert cli('compare','1','2','--context','0')['witness']['status']=='inconclusive'
    assert 'context' not in cli('compare','1','2','--relation-only')
    # Choose an actual budget between determining the order and computing the context.
    needed=cli('compare','2','1','--relation-only')['usage']['states']
    assert cli('--budget',needed,'compare','2','1','--relation-only')['relation']=='>'
    assert cli('--budget',needed,'compare','2','1',code=3)['status']=='resource_limit'
    with TemporaryDirectory() as work:
        export=Path(work)/'ruling.pzn'
        cli('--export-book',export,'compare','1','2')
        for name, value in [('result_G_plus_C','0'),('result_H_plus_C','1'),
                            ('context_C','-1')]:
            assert cli('--book',export,'compare',name,value)['relation']=='='
        # A computed long integer uses only legal bounded literals when exported.
        source=cli('--export-book',Path(work)/'int.pzn','inspect','128+1')
        assert source['games']['G']['canonical']=='{128|}'
        assert cli('--book',Path(work)/'int.pzn','compare','result_G','128+1')['relation']=='='
    return records


def experiment(raw_path):
    a = Arena(Budget(2000000))
    games=day_two(a)
    canon={g:a.canonical(g) for g in games}
    self_draws={}
    visits=0
    for g in games:
        result,n=difference_tree(a.nodes,g,g)
        visits += n
        assert result=='='
        self_draws[g]=a.canonical(a.add(canon[g],a.negative(canon[g])))
        assert self_draws[g]==a.zero
    totals={k:0 for k in ('<','>','||','=')}
    expected={'<':'L','>':'R','||':'N','=':'P'}
    raw=io.StringIO()
    writer=csv.writer(raw,lineterminator='\n')
    writer.writerow(['G','H','order','canonical_C','canonical_H_plus_C',
                     'G_plus_C_class','H_plus_C_class','tree_H_minus_G','tree_visits'])
    for gi,g in enumerate(games):
        c=a.negative(canon[g])
        for hi,h in enumerate(games):
            order=a.compare(g,h)
            tree,n=difference_tree(a.nodes,h,g)
            visits += n
            total=a.add(canon[h],c)
            value=a.canonical(total)
            cls=a.outcome(total)
            assert cls==expected[order]
            assert cls=={'>':'L','<':'R','||':'N','=':'P'}[tree]
            assert (value==a.zero)==(order=='=')
            writer.writerow([gi,hi,order,a.label(c),a.label(value),'P',cls,tree,n])
            totals[order]+=1
    if raw_path:
        with raw_path.open('xb') as f, gzip.GzipFile(filename='',mode='wb',mtime=0,fileobj=f) as z:
            z.write(raw.getvalue().encode('ascii'))
    return dict(raw_pairs=sum(totals.values()),explicit_visits=visits,
                relations=totals,distinct_separated=sum(totals.values())-totals['='],
                equal_with_two_zero_sums=totals['='],mismatches=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',type=Path)
    args=parser.parse_args()
    print(json.dumps(dict(cli=exercise_cli(),day2=experiment(args.raw)),ensure_ascii=False,indent=2))

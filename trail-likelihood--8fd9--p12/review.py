"""Print a compact, point-addressable review from an offline match report."""
import argparse
from trail import read


def render(report):
    print('轨迹',report['trace'],'·',report['source'])
    print('模型', report['model_hash'][:16], '  坐标',report['trace_hash'][:16])
    rows=report['points']
    selected=set(report['review_indices'])
    print(f'共 {len(rows)} 个点，{len(selected)} 个待核对。序号从 0 起。')
    print('index  匹配边       最近边       备选边       差值/nat  残差/m  训练标签   复核依据')
    for r in rows:
        if r['index'] not in selected:
            continue
        flags=[]
        if r['ambiguous']:
            flags.append('近似并列')
        if r['off_map']:
            flags.append('偏离路网')
        if r['nearest']!=r['edge']:
            flags.append('连续路径改判')
        if r.get('training_label',r['edge'])!=r['edge']:
            flags.append('标注有分歧')
        margin='—' if r['margin_nats'] is None else f"{r['margin_nats']:.2f}"
        print(f"{r['index']:>5}  {r['edge']:<12} {r['nearest']:<12} {r['alternate'] or '—':<12}"
              f" {margin:>6}  {r['residual_m']:>6.2f}  {r.get('training_label','—'):<10} {', '.join(flags)}")


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('match')
    render(read(cli.parse_args().match))

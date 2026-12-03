"""Compile a rising-shed WIF to a labeled treadle board and ordered foot score."""
import argparse
import configparser
import csv
import json
import os
from pathlib import Path
import shutil
import tempfile
from solve import read_loom, run, travel_between
from verify import compare
from wif import encode, indices, read_draft, write_draft


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def compile_to(source, loom_path, out, budget, cyclic=False):
    if not 0 <= budget <= 2_000_000:
        raise ValueError('budget must be 0..2000000')
    if out.exists():
        raise ValueError(f'output path already exists: {out}')
    draft = read_draft(source)
    loom = read_loom(json.loads(loom_path.read_text(encoding='utf-8')))
    status, best, stats = run(draft, loom, budget, cyclic)
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=out.parent))
    try:
        report = dict(status=status, search=stats)
        if cyclic:
            report['travel_model'] = 'repeating_pattern'
        if best is not None:
            score, board, steps = best
            report['cost'] = dict(double_picks=score[0], foot_travel=score[1])
            if cyclic:
                report['cycle'] = dict(first_position=steps[0][:2], last_position=steps[-1][:2],
                                       return_travel=travel_between(steps[0], steps[-1]),
                                       selected_board_foot_plan='optimal')
            write_draft(stage/'woven.wif', draft, board, steps)
            report['verification'] = compare(source, stage/'woven.wif')
            with (stage/'tieup.csv').open('w',newline='',encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['treadle','tie_to_shafts'])
                writer.writerows((j, encode(indices(x))) for j,x in enumerate(board,1))
            with (stage/'score.csv').open('w',newline='',encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['pick','left_position','right_position','left_press','right_press','raised_shafts'])
                for p,(l,r,pressed) in enumerate(steps,1):
                    writer.writerow((p,l,r or '',int(l in pressed),int(r in pressed),encode(indices(draft.picks[p-1]))))
        dump(stage/'report.json', report)
        os.rename(stage, out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='WIF 1.1, explicitly rising shed')
    parser.add_argument('loom', type=Path, help='JSON loom profile')
    parser.add_argument('out', type=Path, help='new output directory')
    parser.add_argument('--budget', type=int, default=10000, help='maximum exhaustive boards, after bounded seeds')
    parser.add_argument('--cycle', action='store_true', help='minimize travel per repeat, including last to first')
    a = parser.parse_args()
    try:
        report = compile_to(a.source,a.loom,a.out,a.budget,a.cycle)
        print(json.dumps(report,ensure_ascii=False))
        return {'optimal':0,'feasible':0,'infeasible':3,'unknown':4}[report['status']]
    except (configparser.Error, ValueError, KeyError, OSError) as exc:
        parser.exit(2,f'input/output error: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())

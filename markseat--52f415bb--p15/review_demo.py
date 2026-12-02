"""Replay calibration, review sorting and explicit designer confirmation on Noto Sans."""
import argparse
import gzip
import json
from pathlib import Path

import markseat as app

ROOT=Path(__file__).resolve().parent


def run(output):
    source=ROOT/'evidence/run/workfont.ttf'
    with app.fresh_dir(output) as folder:
        tr=folder/'training'
        app.train(source,tr,ROOT/'examples/NotoSerif-Regular.ttf',review_tolerance=.05)
        font_model=tr/'model.json.gz'
        model=json.loads(gzip.decompress(font_model.read_bytes()))
        fitting={r['split_group'] for r in model['refs']}
        calibration={r['group'] for r in app.read(tr/'calibration.json')}
        test={r['group'] for r in app.read(tr/'heldout.json')}
        assert not (fitting&calibration or fitting&test or calibration&test)
        review=folder/'review'
        app.suggest(source,font_model,['q','F','J'],review)
        queue=app.read(review/'review-queue.json')
        assert queue[0]['glyph']=='J' and queue[0]['review_first']
        proposal=review/'proposal.json'
        decisions=app.read(review/'decisions.json')
        for row in decisions['decisions']:
            row['action']='recommended'
        app.write_json(folder/'unreviewed.json',decisions)
        try:
            app.publish(source,proposal,folder/'unreviewed.json',folder/'incomplete-proof')
        except ValueError as err:
            refusal=str(err)
        else:
            raise AssertionError('flagged J passed without an explicit choice')
        assert not (folder/'incomplete-proof').exists()
        # Designer uses the original donor's independently recorded coordinate as a known correction.
        observed=app.mark_table(app.TTFont(ROOT/'examples/NotoSans-Regular.ttf'))['bases']['J']
        decisions['decisions'][-1]=dict(glyph='J',action='correct',xy=observed)
        app.write_json(folder/'decisions.json',decisions)
        verified=app.publish(source,proposal,folder/'decisions.json',folder/'final')
        assert verified['J']['placed']==observed
        summary=dict(fit_groups=len(fitting),calibration_groups=len(calibration),test_groups=len(test),
                     overlapping_groups=0,queue=[r['glyph'] for r in queue],flagged_rejection=refusal,
                     donor_J=observed,verified=verified)
        app.write_json(folder/'workflow.json',summary)
        return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_directory')
    print(json.dumps(run(parser.parse_args().new_directory),indent=2))

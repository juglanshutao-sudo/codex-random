"""Independent CLI probes. All mutable inputs live in ephemeral copies."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOW = '2026-09-09T10:15:00Z'


def run(journal, *args, asof=NOW):
    result = subprocess.run([sys.executable,'-B',str(ROOT/'turnback.py'),str(journal),'--as-of',asof,*map(str,args)],
                            text=True,capture_output=True)
    if result.returncode:
        return result.returncode, result.stderr.strip()
    return result.returncode, json.loads(result.stdout) if result.stdout else {}


def put(file, spec):
    file.write_text(json.dumps(spec))


def read(file):
    return json.loads(file.read_text())


def main():
    with tempfile.TemporaryDirectory() as name:
        temp = Path(name)
        m, z = temp/'interrupt', temp/'zenodo'
        shutil.copytree(ROOT/'demo/interruption', m)
        shutil.copytree(ROOT/'demo/zenodo', z)
        rc, sample = run(z/'one-second.json', asof='2026-12-02T18:50:44Z')
        print('zenodo',rc,sample['changes'][0]['identifier'],sample['checkpoint']['until'])
        rc, done = run(m/'completed.json')
        print('ordinary',rc,done['checkpoint']['until'],len(done['changes']),len(done['conflicts']))
        rc, partial = run(m/'incomplete.json')
        print('duplicate',rc,len(partial['changes']),partial['windows'][0]['pages'][-1]['outcome'])
        # Client recognizes the token has expired, never contacts the old one again.
        first=m/'first.xml'
        first.write_text(first.read_text().replace('cursor="0"','expirationDate="2026-09-09T10:13:00Z" cursor="0"'))
        plan=read(m/'incomplete.json')
        plan['windows'][0]['pages']=plan['windows'][0]['pages'][:1]
        j=m/'resume.json'
        put(j,plan)
        rc, partial=run(j)
        print('expired-step1',rc,partial['windows'][0]['state'])
        restarted=m/'restart.xml'
        restarted.write_text(restarted.read_text().replace('10:12:37','10:14:00'))
        plan['windows'][0]['pages'].append({'url':partial['next_request'],'response':'restart.xml'})
        put(j,plan)
        print('expired-step2',run(j)[0:2])
        # The bounded original response predates the end of its window. Re-run next day.
        plan=read(m/'completed.json')
        window=plan['windows'][1]
        plan['windows']=[window]
        del plan['checkpoint']
        raw=(m/'overlap.xml').read_text()
        (m/'early.xml').write_text(raw.replace('2026-09-09T10:12:37Z','2026-09-04T23:59:59Z'))
        window['pages'][0]['response']='early.xml'
        put(j,plan)
        rc, partial=run(j)
        print('unsettled-step1',rc,partial['windows'][0]['state'])
        window['pages'].append({'url':partial['next_request'],'response':'overlap.xml'})
        put(j,plan)
        print('unsettled-step2',run(j)[0:2])
        # These live headers have no membership in maps or one of its descendants.
        (m/'unrelated.xml').write_text(raw.replace('maps:district','maps-other'))
        window['pages']=[{'url':partial['next_request'],'response':'unrelated.xml'}]
        put(j,plan)
        rc,receipt=run(j)
        print('foreign-set',rc,receipt['checkpoint']['until'] if not rc else receipt)
        # Aliases refer to hard-linked raw input, not the original path spelling.
        page=z/'one-second.xml'
        alias=z/'receipt-alias.json'
        os.link(page,alias)
        before=page.read_bytes()
        rc,_=run(z/'one-second.json','--out',alias,asof='2026-12-02T18:50:44Z')
        print('raw-alias',rc,'preserved',before==page.read_bytes())


if __name__ == '__main__':
    main()

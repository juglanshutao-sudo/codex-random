"""Regression for an unterminated note, including a valid preceding multiline note."""
import csv
import io
import shutil
import tempfile
from pathlib import Path
from replay import ROOT, run


def quoted(temp):
    shot = temp/'bad-note'
    shutil.copytree(ROOT/'demo', shot)
    path = shot/'sheet.csv'
    with path.open(encoding='utf8',newline='') as src:
        rows = list(csv.reader(src))
    for multi, physical in [(False,8), (True,9)]:
        rows[3][-1] = 'first line\nsecond line' if multi else ''
        buf = io.StringIO(newline='')
        csv.writer(buf).writerows(rows[:7])
        rest = io.StringIO(newline='')
        csv.writer(rest).writerows(rows[8:])
        path.write_text(buf.getvalue() + '7,.,lamp2,.,wake1,"未闭合\n' + rest.getvalue(),encoding='utf8')
        error = run('render',shot,temp/'failed',ok=False)
        print('multi=',multi,error)
        assert f'第 7 格' in error and f'起始行 {physical}' in error and not (temp/'failed').exists()
    path.write_text('"frame,broken\n',encoding='utf8')
    error = run('check',shot,ok=False)
    assert '表头' in error and '起始行 1' in error
    print(error)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        quoted(Path(d))

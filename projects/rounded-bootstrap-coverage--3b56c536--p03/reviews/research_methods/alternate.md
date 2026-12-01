# Alternate calibration check

```sh
python3 -B - <<'PY'
import subprocess,sys,tempfile,csv
from pathlib import Path
from unittest.mock import patch
import plot
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    subprocess.run([sys.executable,'-B','study.py','--sizes','7','25','--widths','.25','1','--phases','.2','.5','--location','1','--scale','2','--replicates','2','--seed','42','--out',str(p/'run')],check=True)
    with patch.object(plot.plt,'close'):
        plot.render(p/'run/summary.csv',p/'plot.png')
        print([(ax.get_title(),[len(line.get_xdata()) for line in ax.lines if line.get_marker() in ('o','^','s')]) for ax in plot.plt.gcf().axes])
        print('png bytes', (p/'plot.png').stat().st_size)
PY
```

"""Turn an actual separated job into a small repeat-measurement strip."""
import argparse
import csv
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from colorimetry import de00
from ink import digest, put
from inkmodel import Model


def make(args):
    job=json.loads((args.job/'report.json').read_text())
    for key, path in [('condition',args.condition),('chart',args.chart)]:
        if digest(path) != job['source_sha256'][key]:
            raise ValueError('任务所用纸墨条件或色表与当前文件不匹配')
    model=Model(args.condition,args.chart)
    layers=[]
    for n in (1,2):
        with Image.open(args.job/f'plate-{n}.png') as im:
            if im.mode!='L' or list(im.size)!=job['size_wh']:
                raise ValueError('版片灰度模式或尺寸与工单不符')
            layers.append(255-np.asarray(im))
    values, frequency=np.unique(np.stack(layers,axis=-1).reshape(-1,2),axis=0,return_counts=True)
    if np.max(values.sum(axis=1))*100/255 > job['ink_limit_pct']+1e-8:
        raise ValueError('回读版片总墨量超出工单限制')
    # Include the darkest total coverage and the most used colors, in a stable order.
    order=sorted(range(len(values)),key=lambda k:(-int(frequency[k]),tuple(values[k])))
    heavy=int(values.sum(axis=1).argmax())
    selected=[heavy]+[k for k in order if k!=heavy][:11]
    n=len(selected)
    sheet=np.full((2,150,150*n),255,dtype='uint8')
    header='id pixels first_byte second_byte predicted_L predicted_a predicted_b measured_L measured_a measured_b'.split()
    if args.out.exists():raise ValueError('请选择新输出目录')
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as temp:
        dest=Path(temp)/'strip';dest.mkdir()
        with (dest/'measure.csv').open('w',newline='') as f:
            writer=csv.writer(f);writer.writerow(header)
            for i,k in enumerate(selected):
                qty=values[k];lab=model.predict(qty.astype(float)[None,:]*(100/255))[0]
                sheet[:,15:135,150*i+15:150*i+135]=(255-qty)[:,None,None]
                writer.writerow([f'P{i+1:02}',frequency[k],*qty,*lab,'','',''])
        for k in range(2): put(dest/f'strip-{k+1}.png',sheet[k],(300,300))
        hashes={p.name:digest(p) for p in [args.job/'plate-1.png',args.job/'plate-2.png',args.job/'report.json']}
        (dest/'source.json').write_text(json.dumps(hashes,indent=2)+'\n')
        dest.rename(args.out)


def verify(path):
    with path.open(newline='') as f:
        reader=csv.DictReader(f)
        required={'id',*[f'{prefix}_{c}' for prefix in ('predicted','measured') for c in 'Lab']}
        fields=reader.fieldnames or []
        if len(set(fields))!=len(fields) or not required.issubset(fields):
            raise ValueError('测色表列名缺失或重复')
        rows=[]
        seen=set()
        for row in reader:
            if not row['id'] or row['id'] in seen or None in row: raise ValueError('色块标识重复、缺失或列数错误')
            seen.add(row['id'])
            vectors=np.array([[float(row[f'{p}_{c}']) for c in 'Lab'] for p in ('predicted','measured')])
            if not np.isfinite(vectors).all() or np.any((vectors[:,0]<0)|(vectors[:,0]>100)) or np.any(abs(vectors[:,1:])>200):
                raise ValueError('色块测值超界')
            rows.append((row['id'],float(de00(*vectors))))
    if not rows: raise ValueError('空测色表')
    writer=csv.writer(sys.stdout,lineterminator='\n');writer.writerow(['id','deltaE00'])
    writer.writerows(rows)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='action',required=True)
    makep=sub.add_parser('make')
    for name in ('job','condition','chart','out'):makep.add_argument(name,type=Path)
    sub.add_parser('verify').add_argument('measurement',type=Path)
    args=cli.parse_args()
    try:
        if args.action=='make':make(args)
        else:verify(args.measurement)
    except (OSError,KeyError,TypeError,ValueError) as exc:cli.exit(2,f'测色工单错误：{exc}\n')

if __name__=='__main__':
    main()

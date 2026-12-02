"""Patch-based calibration of two black-subtracted, normalized filter responses."""
import csv
import math
from PIL import Image

FIELDS=('patch','role','R','G','B','red_reading','cyan_reading')
BASIS={'black':(0,0,0),'red':(255,0,0),'green':(0,255,0),'blue':(0,0,255)}
HOLDS={'white':(255,255,255),'gray50':(128,128,128),'warm':(192,97,42),'cool':(37,142,209)}


def write_chart(folder):
    with (folder/'readings.csv').open('w',newline='',encoding='utf-8') as target:
        writer=csv.writer(target)
        writer.writerow(FIELDS)
        for role,patches in [('fit',BASIS),('check',HOLDS)]:
            for name,rgb in patches.items():
                writer.writerow([name,role,*rgb,'',''])
                im=Image.new('RGB',(640,360),'black')
                im.paste(rgb,(240,100,400,260))
                im.save(folder/f'{name}.png')


def parse_readings(path):
    readings={}
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if tuple(reader.fieldnames or ())!=FIELDS:
            raise ValueError('readings.csv: expected '+','.join(FIELDS))
        for number,record in enumerate(reader,start=2):
            name=record['patch']
            if not name or name in readings or record['role'] not in ('fit','check') or None in record:
                raise ValueError(f'readings.csv row {number}: missing or duplicate name, bad role or extra field')
            try:
                rgb=tuple(int(record[c]) for c in 'RGB')
                values=tuple(float(record[f'{v}_reading']) for v in ('red','cyan'))
            except (ValueError,TypeError):
                raise ValueError(f'{name}: enter integer RGB codes and numeric filter readings') from None
            if not all(0<=v<=255 for v in rgb) or not all(math.isfinite(v) and v>=0 for v in values):
                raise ValueError(f'{name}: invalid RGB code or nonfinite/negative meter reading')
            readings[name]=(record['role'],rgb,values)
    fit={k:rgb for k,(role,rgb,_) in readings.items() if role=='fit'}
    checks=[rgb for role,rgb,_ in readings.values() if role=='check']
    if fit!=BASIS:
        raise ValueError('fit rows must be black, red, green and blue at their exact primary codes')
    if (255,255,255) not in checks or not any(len(set(c))>1 and sum(v>0 for v in c)>=2 for c in checks):
        raise ValueError('held-out rows must include white and at least one chromatic mixture')
    return readings


def estimate(readings,kind,source,tolerance):
    if not source.strip() or not math.isfinite(tolerance) or not 0<tolerance<=1:
        raise ValueError('provide a nonempty source and a normalized tolerance in (0,1]')
    filters=[]
    checks=[]
    failures=[]
    for j,name in enumerate(('red','cyan')):
        black=readings['black'][2][j]
        gain=[readings[p][2][j]-black for p in ('red','green','blue')]
        scale=sum(gain)
        if min(gain)<0 or not math.isfinite(scale) or scale<=0:
            raise ValueError(f'{name}: primary readings must exceed or equal black with positive finite net sum')
        filters.append(dict(filter=name,black=black,net_primaries=gain,white_scale=scale,row=[g/scale for g in gain]))
    for patch,(role,rgb,values) in readings.items():
        if role!='check':
            continue
        drive=[(c/255/12.92 if c/255<=.04045 else ((c/255+.055)/1.055)**2.4) for c in rgb]
        details={}
        for j,model in enumerate(filters):
            observed=(values[j]-model['black'])/model['white_scale']
            prediction=sum(w*x for w,x in zip(model['row'],drive))
            err=prediction-observed
            if abs(err)>tolerance:
                failures.append(f'{patch}/{model["filter"]}')
            details[model['filter']]=dict(measured_raw=values[j],normalized=observed,predicted=prediction,residual=err)
        checks.append(dict(patch=patch,rgb=rgb,views=details))
    return dict(status='rejected' if failures else 'accepted',kind=kind,source=source,tolerance=tolerance,
                failed_checks=failures,filters=filters,held_out=checks)

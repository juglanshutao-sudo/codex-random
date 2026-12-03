"""Independent reader of JSON, CSV and PCM. No imports from compiler or synthesizer."""
import argparse
import csv
import json
import math
import wave
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

import numpy as np


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def read_csv(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def signal(path):
    with wave.open(str(path),'rb') as w:
        require(w.getsampwidth()==2 and w.getcomptype()=='NONE','需要 16 位未压缩 PCM')
        return w.getframerate(),np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())


def piecewise(tempo, beat):
    # Successive changes contribute slope corrections from their own breakpoints.
    value = F(0)
    previous = F(0)
    for start,rate in tempo:
        value += max(F(0),beat-F(start)) * (F(rate)-previous)
        previous = F(rate)
    return value


def nearest(t, rate):
    x = t*rate
    q,r=divmod(x.numerator,x.denominator)
    return q + (r*2 >= x.denominator)


def onset_from_gap(data, left, right):
    active = np.flatnonzero(data[left:right])
    require(len(active)>0,f'窗口 [{left}, {right}) 没有可检测起音')
    return left+int(active[0])


def inspect(scenario_path, out, replacement=None, table_only=False):
    scene=read_json(scenario_path)
    raw=read_json(scenario_path.parent/scene['score'])
    sol=read_json(out/'solution.json')
    notes={n['id']:n for n in raw['theme']}
    voices={v['id']:v for v in raw['voices']}
    tempo={k:scene.get('tempo',{}).get(k,v['tempo']) for k,v in voices.items()}
    rate=raw['sample_rate']
    def local(v,n,edge):
        return piecewise(tempo[v],F(n['at'])+(F(n['duration']) if edge=='release' else 0))
    if replacement:
        require(replacement[0] in voices and not table_only,'指定有效的核验声部并使用完整音频模式')
    if sol['status']=='conflict':
        require({p.name for p in out.iterdir()}=={'solution.json'},'冲突结果含额外的谱面或音频')
        constraints={m['id']:m for m in scene['meetings']}
        cycle=sol['cycle']
        require(bool(cycle),'空矛盾圈')
        total=F(0)
        for i,e in enumerate(cycle):
            s,t=e['source'],e['target']
            m=constraints[e['meeting']]
            require({s,t}==set(m['voices']) and t==cycle[(i+1)%len(cycle)]['source'],'圈不闭合或边不匹配')
            n=notes[m['note']]
            dt=local(s,n,m['edge'])-local(t,n,m['edge'])
            require(F(e['delta_s'])==dt,'证书边时差不符')
            total+=dt
        require(total!=0 and total==F(sol['sum_s']),'矛盾圈有向和错误')
        return dict(case=scenario_path.stem,cycle_edges=len(cycle),recomputed_sum_s=str(total))
    require(sol['status']=='ok','未知状态')
    rows=read_csv(out/'events.csv')
    events={(r['voice'],r['note']):r for r in rows}
    require(len(events)==len(rows)==len(notes)*len(voices),'事件数、声部或音符缺失/重复')
    for (v,n_id),e in events.items():
        n=notes[n_id]
        require(F(e['beat'])==F(n['at']) and F(e['duration_beats'])==F(n['duration']) and int(e['midi'])==n['midi']+voices[v]['transpose'],'音符不符')
        for edge,stamp,smp in [('attack','on_s','on_sample'),('release','off_s','off_sample')]:
            expected=F(sol['entry_s'][v])+local(v,n,edge)
            require(F(e[stamp])==expected and int(e[smp])==nearest(expected,rate),f'{v}/{n_id}/{edge} 时间不符')
    for m in scene['meetings']:
        a,b=m['voices']
        key='on_s' if m['edge']=='attack' else 'off_s'
        require(events[a,m['note']][key]==events[b,m['note']][key],'指定主题位置未会合')
    from itertools import combinations
    expected_echoes={(a,b,n_id) for n_id in notes for a,b in combinations(voices,2)}
    echo_rows=read_csv(out/'echo.csv')
    require(len(echo_rows)==len(expected_echoes) and {(r['a'],r['b'],r['note']) for r in echo_rows}==expected_echoes,'回声表缺失或重复')
    for r in echo_rows:
        a,b,n=r['a'],r['b'],r['note']
        require(F(r['delta_b_minus_a_s'])==F(events[b,n]['on_s'])-F(events[a,n]['on_s']),'回声时差不符')
    attacks=defaultdict(list)
    for (v,n_id),e in events.items():
        attacks[e['on_s']].append((v,n_id))
    coincidences={t:pair for t,pair in attacks.items() if len({n for _,n in pair})>1}
    result=dict(case=scenario_path.stem,events=len(rows),meetings=len(scene['meetings']),entries_s=sol['entry_s'],
                accidental_examples=list(coincidences.items())[:2])
    if table_only:
        result['scope']='events_only'
        return result
    expected=['mix.wav','ruler.png','performance.mid'] + [k+'.wav' for k in voices]
    missing=[name for name in expected if not (out/name).is_file()]
    require(not missing,'完整作品缺少：'+', '.join(missing))
    from PIL import Image
    with Image.open(out/'ruler.png') as img:
        require(img.format=='PNG' and img.width>=1 and img.height>=1,'无效标尺')
        img.load()
    require((out/'performance.mid').read_bytes().startswith(b'MThd'),'无效 MIDI')
    result['scope']='complete'
    mix_rate,mix=signal(out/'mix.wav')
    require(mix_rate==rate and mix.shape[1]==2,'混音格式不符')
    recombined=np.zeros(mix.shape)
    actual=[]
    for v,spec in voices.items():
        path=replacement[1] if replacement and v==replacement[0] else out/(v+'.wav')
        stem_rate,data=signal(path)
        require(stem_rate==rate and data.shape==(len(mix),1),'分轨格式不符')
        mono=data[:,0]
        last=0
        for n_id in notes:
            e=events[v,n_id]
            on,off=int(e['on_sample']),int(e['off_sample'])
            # Search between midpoint of preceding rest and middle of this note.
            # The supplied motif has a real rest before each interior note.
            found=onset_from_gap(mono,(last+on)//2,(on+off+1)//2)
            require(abs(found-on)<=1,f'{v}/{n_id} 起音位于 {found}，原谱 {on}，偏差 {found-on} samples')
            actual.append(found-on)
            last=off
        angle=(spec['pan']+1)*math.pi/4
        recombined+=mono[:,None]*np.array([math.cos(angle),math.sin(angle)])
    residue=np.abs(np.rint(recombined)-mix).max()
    peak=int(np.abs(mix.astype(np.int32)).max())
    require(residue<=1 and 0<peak<32767,'混音复算或峰值异常')
    result.update(channels=2,frames=len(mix),rate_hz=rate,max_attack_error_samples=max(map(abs,actual)),
                  peak_dbfs=round(20*math.log10(peak/32768),2),
                  rms_dbfs=round(20*math.log10(math.sqrt(np.mean(mix.astype(float)**2))/32768),2),
                  mix_residue_lsb=int(residue))
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('scenario',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--table-only',action='store_true',help='只审查数学证书及表格；默认要求全部媒体')
    parser.add_argument('--replace-stem',nargs=2,metavar=('VOICE','FILE'))
    args=parser.parse_args()
    try:
        print(json.dumps(inspect(args.scenario,args.out,args.replace_stem,args.table_only),ensure_ascii=False))
    except (ValueError,OSError,KeyError) as e:
        parser.exit(1,f'核验失败：{e}\n')

if __name__=='__main__':
    main()

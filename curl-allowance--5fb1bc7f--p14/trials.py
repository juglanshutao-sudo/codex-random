"""Independent classroom trial records, anchored to the unmodified exported score."""
from datetime import date
from model import check, fields, ident, number, provenance, sequence, string, ORIGIN


def blank_log(plan,score_hash,plan_hash):
    return dict(schema='curl-trials/1',score_sha256=score_hash,plan_sha256=plan_hash,origin=None,date=date.today().isoformat(),
                operator='',source='',observations=[
                    dict(id=f'T{i:03}',part=p['id'],blank_mm=p['cut_mm'],trim_mm=None,release_mm=None)
                    for i,p in enumerate(plan['parts'],1)])


def evaluate(score,plan,log,score_hash,plan_hash):
    fields(log,'schema score_sha256 plan_sha256 origin date operator source observations','trial log')
    check(log['schema']=='curl-trials/1','schema','试卷记录版本未支持')
    check(log['score_sha256']==score_hash,'score_sha256','记录绑定的课件不同，请使用最初预留数据对应的课件')
    check(log['plan_sha256']==plan_hash,'plan_sha256','记录绑定的预测计划不同，请使用最初导出的排料包')
    provenance(log,'trial log',('measured','simulated'))
    string(log['operator'],'operator',60)
    parts={p['id']:p for p in score['parts']}
    budgets={p['id']:p for p in plan['parts']}
    batch_info={b['id']:b for b in score['batches']}
    ids=set(); results=[];totals={}
    for t in sequence(log['observations'],'observations',1,500):
        fields(t,'id part blank_mm trim_mm release_mm','observation')
        id_=ident(t['id'],'trial.id')
        check(id_ not in ids,id_,'试卷编号重复')
        ids.add(id_)
        part=t['part']
        check(isinstance(part,str) and part in parts,id_,'部件不存在')
        p=parts[part];budget=budgets[part];batch=p['batch']
        stats=totals.setdefault(batch,dict(entered=0,pending=0,target_missed=0,eligible=0,
                                          within=0,below=0,above=0,extra_needed=0,max_extra_mm=0))
        stats['entered']+=1
        blank=number(t['blank_mm'],id_+'.blank_mm',.01,100000)
        row=dict(t,batch=batch,group=budget['group'],prediction_origin=budget['origin'],
                 batch_measurement_origin=batch_info[batch]['measurement']['origin'],
                 extrapolated=budget['extrapolated'],estimated_mm=[budget['length_low_mm'],budget['length_high_mm']],
                 reserved_mm=budget['cut_mm'],target_release_mm=p['release'])
        results.append(row)
        if t['trim_mm'] is None and t['release_mm'] is None:
            row['result']='pending';stats['pending']+=1;continue
        check(t['trim_mm'] is not None and t['release_mm'] is not None,id_,'修短量与放卷读数需成对填写')
        trim=number(t['trim_mm'],id_+'.trim_mm',0,blank)
        check(trim<blank,id_,'修短后纸条应有正长度')
        core=batch_info[batch]['core_mm']
        release=number(t['release_mm'],id_+'.release_mm',core+1e-6,100)
        # A trial includes the same glue allowance as the forecast. No change to calibration.
        used=round(blank-trim,8)
        row['used_mm']=used
        if not p['release'][0]<=release<=p['release'][1]:
            row['result']='target_missed';stats['target_missed']+=1;continue
        stats['eligible']+=1
        low,high=row['estimated_mm']
        category='below' if used<low else 'above' if used>high else 'within'
        row.update(result=category,extra_mm=max(0,round(used-budget['cut_mm'],8)))
        stats[category]+=1
        if row['extra_mm']:
            stats['extra_needed']+=1
            stats['max_extra_mm']=max(stats['max_extra_mm'],row['extra_mm'])
    return dict(schema='curl-trial-report/1',title=score['title'],score_sha256=score_hash,plan_sha256=plan_hash,
                session={k:log[k] for k in ('origin','date','operator','source')},groups=totals,observations=results)


def report_text(report):
    meta=report['session']
    lines=[f"{report['title']} · 独立试卷记录 · {ORIGIN[meta['origin']]} · {meta['date']} · {meta['operator']}",
           '来源 '+meta['source']]
    for k,g in report['groups'].items():
        rows=[r for r in report['observations'] if r['batch']==k]
        evidence='、'.join(sorted({ORIGIN.get(r['prediction_origin'],'理想紧卷') for r in rows}))
        thickness='、'.join(sorted({ORIGIN[r['batch_measurement_origin']] for r in rows}))
        lines.append(f"{k}（原区间 {evidence}，纸厚 {thickness}）：直径达标 {g['eligible']} 件，其中区间内 {g['within']}、低于 {g['below']}、"
                     f"高于 {g['above']}；达标件超预裁 {g['extra_needed']} 件（最大缺 {g['max_extra_mm']:g} mm）。"
                     f"直径未达标 {g['target_missed']}，待测 {g['pending']}。")
        for r in rows:
            if r.get('extra_mm',0)>0:
                lines.append(f"  {r['id']} / {r['part']} 达到目标直径时用 {r['used_mm']:g} mm，原预裁 {r['reserved_mm']} mm。")
    return '\n'.join(lines)

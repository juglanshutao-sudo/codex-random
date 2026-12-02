"""Recover all three authored studies from the actually generated candidate."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from interlock_forge.model import make_recipe,validate_recipe,write_json
from interlock_forge.solver import analyse
from interlock_forge.validator import validate_trace

def main():
    p=argparse.ArgumentParser();p.add_argument('--out-dir',default='rebuilt-examples');p.add_argument('--install-presets',action='store_true');a=p.parse_args();out=Path(a.out_dir)
    if out.exists() and any(out.iterdir()):p.error('output folder must be empty')
    candidate=json.loads((ROOT/'evidence/candidate-4-group-10.json').read_text());base=candidate['pieces']
    changed={k:[list(v) for v in cs] for k,cs in base.items()};changed['D'].remove([0,0,0]);changed['C'].append([0,0,0])
    specs=[('apprentice','01 / Apprentice Loop',{'A':base['A']+base['C'],'B':base['B'],'D':base['D']},{'first_key':'A','recursive_depth':1,'min_first_level':1}),
           ('paired-slide','02 / Paired Descent',base,{'first_key':'A','min_first_level':2}),
           ('changed-key','03 / Second Key',changed,{'first_key':'B','min_first_level':3})]
    report=[]
    for slug,title,pieces,goals in specs:
        r=make_recipe(pieces,title,goals=goals)
        for part in r['pieces']:part['colour']={'A':'#d59837','B':'#287c7a','C':'#c55b45','D':'#526784'}[part['id']]
        r=validate_recipe(r,False);solution=analyse(r);solution['validation']=validate_trace(r,solution)
        if solution['status']!='solved' or not solution['targets_met'] or not solution['validation']['valid']:raise RuntimeError(slug+' failed: '+str(solution))
        write_json(out/(slug+'.json'),r);write_json(out/(slug+'.solution.json'),solution)
        if a.install_presets:write_json(ROOT/'interlock_forge/presets'/(slug+'.json'),r)
        row={'study':slug,'recipe_hash':r['fingerprint'],'candidate_trial':candidate['trial'],'metrics':solution['metrics'],'first_release':solution['first_release'],'validation':solution['validation']};report.append(row)
        print(slug,r['fingerprint'],solution['metrics']['level_profile'],flush=True)
    write_json(ROOT/'evidence/recovery-design-results.json',report)

if __name__=='__main__':main()

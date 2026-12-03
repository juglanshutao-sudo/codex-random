from pathlib import Path
import json,csv,sys,subprocess
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
def run(tag,args):
 q=dest/tag
 p=subprocess.run([sys.executable,'shoal.py',*args,'--out',q],capture_output=True,text=True)
 print(tag,p.returncode,p.stderr.strip());return q
src='samples/D00158_MB_VR_MLLW_7of11.bag'
a=run('real',[src,'--threshold','25'])
print('exports',[(name,len(list(csv.DictReader((a/name).open())))) for name in ['layers.csv','regions.csv','nodes.csv']],len(json.loads((a/'nodes.geojson').read_text())['features']))
q=run('cutoff',[src,'--layer','fine-2-3','--bbox','598550','2798440','598565','2798460','--threshold','25.6746215'])
print('threshold',list(csv.DictReader((q/'layers.csv').open()))[0])
r=run('gap',['samples/derived-one-gap.bag','--layer','fine-2-3','--bbox','598550','2798440','598565','2798460'])
print('gap',list(csv.DictReader((r/'nodes.csv').open())))

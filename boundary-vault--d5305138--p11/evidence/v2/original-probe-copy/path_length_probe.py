"""Independent on-disk manifest construction: valid hashes, invalid full path."""
import hashlib
import json
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--code',type=Path,default=HERE.parents[2])
parser.add_argument('--output',type=Path,default=HERE/'path-length-repeat.json')
options=parser.parse_args()
CODE=options.code.resolve()
WORK=Path(tempfile.mkdtemp(prefix='path-length-',dir=HERE/'tmp'))
REPO = WORK / 'repo'

def cli(*args):
    p = subprocess.run([sys.executable, '-B', '-m', 'boundary_vault', *map(str,args)],
                       cwd=CODE, text=True, capture_output=True)
    return {'argv': [sys.executable, '-B', '-m', 'boundary_vault', *map(str,args)],
            'cwd': str(CODE), 'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}

def put(kind, value):
    raw=(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
    digest=hashlib.sha256(raw).hexdigest()
    (REPO/kind/(digest+'.json')).write_bytes(raw)
    return digest

init=cli('init',REPO)
assert init['exit_code']==0,init
config=json.loads((REPO/'config.json').read_text())
tree=put('trees',{'format':1,'mode':448,'mtime_ns':0,'entries':[
    {'name':'x','type':'file','mode':384,'mtime_ns':0,'size':0,
     'sha256':hashlib.sha256(b'').hexdigest(),'chunks':[]}]})
component='d'*255
for _ in range(16):
    tree=put('trees',{'format':1,'mode':448,'mtime_ns':0,'entries':[
        {'name':component,'type':'dir','tree':tree}]})
sid=put('snapshots',{'format':1,'repo_id':config['id'],'created_ns':1,
    'label':'reviewer valid hashes but too-long leaf','source_name':'reviewer',
    'tree':tree,'counts':{'files':1,'directories':17,'bytes':0,'chunk_references':0},
    'chunker':config['chunker'],'compression':config['compression']})
verify=cli('verify',REPO,sid)
restore=cli('restore',REPO,sid,'--into',WORK/'target')
length=len(('/'.join([component]*16)+'/x').encode())
result={'relative_file_path_bytes':length,'documented_limit':4096,
        'all_components_bytes':255,'directory_depth':16,
        'init':init,'verify':verify,'restore':restore,
        'target_exists':(WORK/'target').exists()}
options.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
assert verify['exit_code']==0 and json.loads(verify['stdout'])['ok'] is True
assert restore['exit_code']==3 and not result['target_exists']

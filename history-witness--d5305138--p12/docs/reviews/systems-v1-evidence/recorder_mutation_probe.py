"""Independent regression: recording must retain values at the event time."""
import copy
import json
import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--code',type=Path,default=HERE.parents[2])
parser.add_argument('--out',type=Path,default=HERE/'mutation-repeat')
options=parser.parse_args()
ROOT=options.code.resolve()
OUT=options.out.resolve()
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
from history_witness.record import Recorder
from history_witness.search import check

recorder=Recorder('cas-register',0)
state=[0]
request={'value':1}
def write():
    state[0]=request['value']
    return None
recorder.call('writer','write',request,write)
observed=recorder.call('reader','read',{},lambda:state[0])
assert observed==1
captured=recorder.history()
before=copy.deepcopy(list(captured.records))
before_digest=captured.digest
before_result=check(captured)
captured.write(OUT/'recorder-before.jsonl')

# The completed request object is reused after both operations, with no new
# register operation. This must not rewrite the already-recorded invocation.
request['value']=2
after=copy.deepcopy(list(captured.records))
after_digest=captured.digest
after_result=check(captured)
captured.write(OUT/'recorder-after.jsonl')

# Also characterize mutable initial state and response payloads.
initial={'seed':0}
other=Recorder('cas-register',initial)
initial['seed']=99
response={'snapshot':0}
returns=Recorder('cas-register',{'snapshot':0})
returns.call('reader','read',{},lambda:response)
response['snapshot']=77
result={'before_records':before,'after_records':after,
    'before_digest':before_digest,'after_digest':after_digest,
    'before_status':before_result['status'],'after_status':after_result['status'],
    'actual_register_value':state[0],
    'initial_after_external_mutation':other.history().meta['initial'],
    'response_after_external_mutation':returns.history().records[-1]['result']}
(OUT/'recorder-mutation-probe.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
assert before_result['status']=='linearizable'
assert after_result['status']=='nonlinearizable'
assert before_digest!=after_digest and state[0]==1

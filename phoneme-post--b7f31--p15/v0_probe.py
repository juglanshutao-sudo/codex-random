"""Reproduce the 7-word mechanism check in evidence/v0.json."""
import json
from engine import train, decode, load

pairs = [('ship','SH IH P'), ('shop','SH AA P'), ('shed','SH EH D'),
         ('thin','TH IH N'), ('shin','SH IH N'), ('bin','B IH N'), ('pin','P IH N')]
model = train({w:[tuple(p.split())] for w,p in pairs})
print(json.dumps({'training_trace': model['trace'], 'input': 'shib',
                  'prediction': decode(load(model),'shib'),
                  'sh_rules': model['rules'].get('sh',[])}, indent=2))

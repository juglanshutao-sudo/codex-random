#!/bin/sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
set -x
python3 -m unittest -v test_ledger test_boundary
python3 ledger.py replay evidence/pin
python3 ledger.py replay evidence/plate
python3 ledger.py replay evidence/sweep
python3 ledger.py replay evidence/v2/cold
python3 - <<'PY'
from ledger import scan_case,read_json
from fin_model import compute
from tip_boundary import TipBoundary
p=read_json('protocol.json')
for M in p['mL']:
 for b in p['Bi_side']:
  c=scan_case(p['fixture'],M,b,1,32)
  t=TipBoundary.from_case(c)
  print('M',M,'Bi',b,'rho_equal_accuracy',format(t.rho_equal_accuracy,'.12g'),'rho_equal_flux',format(t.rho_equal_flux,'.12g'))
for rho in (.95,1):
 c=scan_case(p['fixture'],.2,.05,rho,32)
 r,_=compute(c, profile=False)
 print('M=.2 Bi=.05 rho',rho,'corrected signed relative error',format(r['err_corrected'],'.12g'))
PY

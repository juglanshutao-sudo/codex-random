"""Closed-form Gaussian whole-line check and translation counterexample."""
import json, math, pathlib, subprocess, sys
exe = pathlib.Path(sys.argv[1]).resolve()/'run.py'
def measure(*args):
    return json.loads(subprocess.check_output([sys.executable,'-B',str(exe),'--seed','2951','--reps','2000',*args]))
for n in (4,9,17):
    result = measure('--n',str(n))
    c = result['critical']['t']
    # F(2,nu) has elementary survival (1+2f/nu)^(-nu/2).
    exact = 1 - (1+c*c/(n-2))**(-(n-2)/2)
    line = next(domain for domain in result['domains'] if domain['domain']=='line')
    assert abs(line['t_exact']-exact)<1e-12
    assert abs(line['WH_exact']-.95)<1e-10
    print(n, 'analytic t whole-line',exact,'observed',line['t_rate'])
def line_hits(shift):
    values=','.join(str(shift+i) for i in (0,2,4,6))
    row=next(r for r in measure('--design='+values)['domains'] if r['domain']=='line')
    return row['t_hits'],row['WH_hits']
plain,translated=line_hits(0),line_hits(10**16)
print('paired whole-line hits (same centered design):',plain,translated,'equal',plain==translated)

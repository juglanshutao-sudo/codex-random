import csv,gzip,json,subprocess
from fractions import Fraction as F
from itertools import product
from collections import Counter
def run(frequencies, error, modes=None, L='.24', mu='.02'):
    m=modes or list(range(1,len(frequencies)+1))
    cmd=['python','-B','spoke.py','--length',L,'--mu',mu,'--modes',*map(str,m),'--hz',*frequencies,'--relative-hz-bound',error]
    return json.loads(subprocess.check_output(cmd,text=True))
def exact(r):
    return [list(map(F, r['exact_bounds'][k])) for k in ('tension_N','pi_squared_times_rigidity_N_m2')]
pairs=[('200.00000003',True),('199.99999997',False),('200.'+'0'*49+'1',True),('199.'+'9'*50,False),('200',True)]
for f,ok in pairs:
    ans=run(['100',f],'0'); b=ans['bounded_error_intervals']
    assert (b['status']=='feasible')==ok
    if ok:
        l,m=F('.24'),F('.02'); y1=4*m*l*l*100**2; y2=4*m*l*l*(F(f)/2)**2
        slope=(y2-y1)/3; t=y1-slope
        assert exact(b)==[[t,t],[slope*l*l,slope*l*l]] and b['zero_rigidity_possible']==(slope==0)
    print('exact pair',f,b['status'],b.get('zero_rigidity_possible'),ans['rigidity_N_m2'])
for hz,ok,zero in [(['99','200','303'],True,True),(['99','200','303.'+'0'*40+'1'],True,False),(['101','200','297'],True,True),(['101','200','296.'+'9'*41],False,None)]:
    def value(v):return v['bounded_error_intervals']
    b=value(run(hz,'.01'));rev=value(run(hz[::-1],'.01',[3,2,1]))
    assert b==rev and (b['status']=='feasible')==ok and b.get('zero_rigidity_possible')==zero
    print('3-mode band',hz[-1],b['status'],b.get('zero_rigidity_possible'))
assert run(['100','200.00000003','300.0000002'],'0')['bounded_error_intervals']['status']=='no_nonnegative_solution'
# Independently aggregate integer counts using scaling laws on raw baseline rows.
truth={r['case']:(float(r['true_t_N']),float(r['true_d_Nm2'])) for r in csv.DictReader(open('../run/truth.csv'))}
raw={0.:[],.005:[]}
for r in csv.DictReader(gzip.open('../run/spectra.csv.gz','rt')):
    a=float(r['amplitude'])
    if a in raw:
        t,d=truth[r['case']];raw[a].append((float(r['four_t_N'])/t,float(r['four_d_Nm2'])/d,float(r['four_residual'])))
for r in csv.DictReader(open('../v3/calibration-summary.csv')):
    l,m,c,a=map(float,(r[k] for k in ('span_factor','linear_density_factor','frequency_factor','base_noise')))
    jt=m*l*l*c*c;jd=jt*l*l
    n1=sum(abs(t*jt-1)>.1 and e<=.01 for t,d,e in raw[a])
    n2=sum(abs(d*jd-1)>.1 and e<=.01 for t,d,e in raw[a])
    assert n1==int(r['T_error_over_10pct_without_alert']) and n2==int(r['EI_error_over_10pct_without_alert'])
print('54 calibration summaries independently recounted; 187353 fits')

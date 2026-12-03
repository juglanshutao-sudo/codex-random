import json, math, subprocess, sys, tempfile
from pathlib import Path

project=Path(sys.argv[1]); worst=0.; largest_sample=0.; largest_spectrum=0.
def run(*args):
    return subprocess.check_output([sys.executable,'-B',str(project/'alias_lab.py'),*args],text=True)
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'signal.json'
    for n,sh in [(2,[0,0,0,0]),(10,[0,.25,.5,.75]),(38,[.01,.01000001,.24,.9807]),
                 (4096,[.9999999999999999,0,.125,.5])]:
        shifts=list(map(str,sh)); path.write_text(run('blind','--n',str(n),'--shifts',*shifts))
        signal=json.loads(path.read_text()); m=n//2
        report=json.loads(run('inspect',str(path),'--n',str(n),'--shifts',*shifts,'--json'))
        result=report['results'][-1]
        assert result['accepted'] and result['wrong'] and result['calls']==2*n
        largest_sample=max(largest_sample,*map(abs,result['means']))
        def product(u):
            return math.prod(2*math.sin(math.pi*(u-s))**2 for s in sh)
        grid=[j/23 for j in range(23)]; z=sum(map(product,grid))/len(grid)
        deviations=[]
        for j in range(31):
            u=(j+.37)/31
            fourier=sum(a*math.cos(math.tau*(k//m)*u)+b*math.sin(math.tau*(k//m)*u)
                        for k,a,b in signal['terms'])+signal['constant']
            deviations.append(abs(fourier-product(u)/z))
        worst=max(worst,*deviations); largest_spectrum=max(largest_spectrum,max(k for k,a,b in signal['terms']))
        print(n,sh,'means',result['means'],'max point difference',max(deviations))
assert largest_sample<1e-11 and worst<1e-11
print('largest node mean, point discrepancy, highest harmonic:',largest_sample,worst,largest_spectrum)

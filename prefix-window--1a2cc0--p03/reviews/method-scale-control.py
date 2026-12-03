from decimal import Decimal as D
import json, math, subprocess, sys
for gain in ('1e-77','1e-78','1e-79','1e-80','1e-100'):
    proc=subprocess.run([sys.executable, '-B', 'noise.py', 'compare', '--tap', '0:'+gain, '--offset','0','--snr-db','25'],capture_output=True,text=True)
    proc.check_returncode()
    assert not proc.stderr,proc.stderr
    z=json.loads(proc.stdout)['equalizers']['zf']
    ref=D('1e-5')/(32*D(gain)**4)
    if ref>D.from_float(sys.float_info.max):
        assert z['conditional_variance'] is None and z['conditional_variance_status']=='exceeds_float64_range'
    else:
        assert math.isclose(float(ref),z['conditional_variance'],rel_tol=2e-14)
    assert math.isfinite(z['expected_mse']) and math.isfinite(z['active_mse'])
    print(gain, ref, z['conditional_variance'],z.get('conditional_variance_status','finite'),z['expected_mse'])

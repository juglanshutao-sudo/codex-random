"""Direct Euclidean dual frame vs reported aggregate gains; exercise public numerical boundary."""
import numpy as np
import json, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
with TemporaryDirectory() as tmp:
    inp=Path(tmp)/"input.json"; out=Path(tmp)/"out.json"
    for floor in [0.,.03125,1e-210]:
        cfg=dict(samples=30,length=5,hops=[5],hann_floors=[floor],trials=128,seed=53)
        inp.write_text(json.dumps(cfg)); out.unlink(missing_ok=True)
        proc=subprocess.run([sys.executable,"-B","phase_scan.py",str(inp),"--output",str(out)],text=True,capture_output=True)
        if floor==1e-210:
            print("strictly positive but outside energy range",proc.returncode,proc.stderr.strip())
            assert proc.returncode==2 and not out.exists() and "numerical range" in proc.stderr
            continue
        row=json.loads(out.read_text())["cases"][-1]
        if not floor:
            assert row["status"]=="singular";print("exact zero:",row["status"]);continue
        w=floor+np.sin(np.pi*np.arange(5)/5)**2
        w*=np.sqrt(5)/np.linalg.norm(w)
        dft=np.fft.fft(np.eye(5),axis=0,norm="ortho")
        A=np.kron(np.eye(6),dft@np.diag(w))
        B=np.linalg.inv(A)
        expected=np.linalg.norm(B,ord="fro")/np.sqrt(A.shape[0])
        actual=row["coherent_rms_across_offsets"]
        assert np.isclose(expected,actual,rtol=1e-12)
        print("direct 30×30 inverse Frobenius RMS",expected,"vs equal-power phase average",actual)

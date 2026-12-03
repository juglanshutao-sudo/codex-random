"""Independent GNU MPFR oracle for a positive power-of-two-scaled source grid."""
import ctypes as c
from ctypes.util import find_library
import json
from pathlib import Path
import subprocess
import sys

project=Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
mp=c.CDLL(find_library("mpfr"))
class Number(c.Structure):
    _fields_=[("prec",c.c_long),("sign",c.c_int),("exp",c.c_long),("limbs",c.POINTER(c.c_ulong))]
ptr=c.POINTER(Number)
mp.mpfr_init2.argtypes=[ptr,c.c_long]
mp.mpfr_clear.argtypes=[ptr]
mp.mpfr_set_ui.argtypes=[ptr,c.c_ulong,c.c_int]
mp.mpfr_get_ui.argtypes=[ptr,c.c_int]
mp.mpfr_get_ui.restype=c.c_ulong
mp.mpfr_get_version.restype=c.c_char_p
print("GNU MPFR",mp.mpfr_get_version().decode())
for g,p,q in ((10,3,4),(10,3,5),(10,7,11),(14,8,13)):
    target,middle=Number(),Number()
    mp.mpfr_init2(c.byref(target),p)
    mp.mpfr_init2(c.byref(middle),q)
    def rounded(value,reg,mode):
        mp.mpfr_set_ui(c.byref(reg),value,mode)
        return mp.mpfr_get_ui(c.byref(reg),0)
    counts=[0,0]
    first=[None,None]
    for n in range(2**g,2**(g+1)):
        ref=rounded(n,target,0)
        mid_nearest=rounded(n,middle,0)
        down,up=(rounded(n,middle,mode) for mode in (3,2))
        step=2**(g+1-q)
        mid_odd=down if down==up or down//step%2 else up
        for kind,via in enumerate([mid_nearest,mid_odd]):
            if rounded(via,target,0)!=ref:
                counts[kind]+=1
                if first[kind] is None:
                    first[kind]=n
    mp.mpfr_clear(c.byref(target))
    mp.mpfr_clear(c.byref(middle))
    cmd=[sys.executable,"-B",project/"relay.py","scan","--grid-bits",str(g),"--q",str(q),"--p",str(p)]
    data=json.loads(subprocess.check_output(cmd))["modes"]
    assert [(data[k]["count"],data[k]["least_tick"]) for k in ("nearest","odd")]==list(zip(counts,first))
    print("g,p,q",g,p,q,"counts",counts,"first source ticks",first,"checked",2**g)

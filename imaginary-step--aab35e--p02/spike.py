"""Reproduce V0 with native Python complex and real float arithmetic."""
import json

def run():
    rows=[]
    x=2.0
    for name,f in (("square",lambda z:z*z),("conjugate",lambda z:z*z.conjugate())):
        for h in (1e-5,1e-20):
            z=complex(x,h)
            rows.append(dict(expression=name,h=h,real=f(x),cs=f(z).imag/h,
                             central=(f(x+h)-f(x-h))/(2*h),plus_dx=(x+h)-x,minus_dx=x-(x-h)))
    return rows

if __name__=="__main__":
    print(json.dumps(run(),indent=2))

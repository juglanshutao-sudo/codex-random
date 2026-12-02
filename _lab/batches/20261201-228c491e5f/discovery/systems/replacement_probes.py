"""Small independent baselines for replacement topics, not production implementations."""
import json
import math
import subprocess


def mro_example():
    base = type("Basis", (), {})
    left = type("Left", (base,), {})
    right = type("Right", (base,), {})
    good = type("Good", (left, right), {})
    reverse = type("Reverse", (right, left), {})
    try:
        type("Broken", (good, reverse), {})
    except TypeError as exc:
        error = str(exc)
    perl = """use mro 'c3'; package Basis; package Left; our @ISA=('Basis'); package Right; our @ISA=('Basis'); package Good; our @ISA=('Left','Right'); package main; print join(',', @{mro::get_linear_isa('Good','c3')})"""
    result = subprocess.check_output(["perl","-e",perl], text=True).split(",")
    return {"cpython":[c.__name__ for c in good.__mro__], "perl":result, "inconsistent":error}


def span_example():
    angle = math.radians(20)
    def span(z,k,x):
        return math.cos(angle)*(math.pi*(k-.5)+z*(math.tan(angle)-angle))+2*x*math.sin(angle)
    reference = [(24,3,7.7165),(30,4,10.7526),(64,8,23.0373)]
    rows = [{"z":z,"k":k,"computed":span(z,k,0),"KG_table_mm":known,"abs_error_mm":abs(span(z,k,0)-known)} for z,k,known in reference]
    z,k,x=30,4,0.25
    design = span(z,k,x)
    changed=design-0.1*math.cos(angle)
    return {"external_cases":rows,"theoretical_x":x,"span_after_0.1mm_reference_thinning":changed,
            "inferred_x_if_thinning_ignored":(changed-span(z,k,0))/(2*math.sin(angle))}


def biquad_example():
    # y[n] = -0.75 y[n-1] + 0.0625 y[n-2], exactly represented; all inputs zero.
    from fractions import Fraction
    state=(1,-1)
    exact=(Fraction(1),Fraction(-1))
    states=[]
    for _ in range(8):
        states.append(state)
        y=round((-12*state[0]+state[1])/16)
        state=(y,state[0])
        exact=((-12*exact[0]+exact[1])/16,exact[0])
    radius=max(abs((-.75+s*math.sqrt(.75**2+.25))/2) for s in [-1,1])
    return {"coeff_q4":[-12,1],"pole_radius":radius,"initial_output_lsb":[1,-1],
            "fixed_states":states,"linear_output_after_eight_lsb":float(exact[0])}


if __name__=="__main__":
    print(json.dumps({"P13":mro_example(),"P15":span_example(),"P16":biquad_example()},indent=2))

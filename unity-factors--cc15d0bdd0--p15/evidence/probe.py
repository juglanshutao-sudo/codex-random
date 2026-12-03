"""V0 experiment. The reference algebra package is optional outside this experiment."""
import json
import sympy as s

x = s.Symbol("x")
# A floating-point test mistakes a point near 1 for the exact root 1.
h = 10**60
close = s.Poly(h*x-(h+1), x)
double = s.Poly((x+1)**2, x)
identity_only = s.Poly(x*x-1, x)
gate = {
    "near_one": {"input": ["-" + str(h+1), str(h)],
                 "float_root_equals_one": float(s.Rational(h+1,h)) == 1,
                 "exact_value_at_one": int(close.eval(1))},
    "double_minus_one": {"input": [1,2,1],
                         "gcd_with_x2_minus_one_degree": int(s.gcd(double, s.Poly(x*x-1,x)).degree()),
                         "factor_list_multiplicity": double.factor_list()[1][0][1]},
    "omitted_factor": {"input": [-1,0,1], "range":[1,2], "reported_orders":[1],
                       "cofactor":[1,1],
                       "product_matches": s.expand((x-1)*(x+1))==identity_only.as_expr(),
                       "cofactor_at_minus_one": int((x+1).subs(x,-1))},
    "phi_105": {"degree": int(s.totient(105)),
                "coefficient_at_7": int(s.Poly(s.cyclotomic_poly(105,x),x).nth(7))},
    "reference_version": s.__version__
}
print(json.dumps(gate, ensure_ascii=False, indent=2))

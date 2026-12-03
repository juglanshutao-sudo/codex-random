"""两访观测等价与第三访的前向预测，使用确定性有理数频率。"""
from fractions import Fraction as F
from itertools import product
from math import log

from quadrats import csv_file, fit, summarize


def occupied_history(h, p):
    return p**h.count("1") * (1-p)**h.count("0")


def probability(h, psi, classes):
    absent = (1-psi) if "1" not in h else F(0)
    return absent + psi * sum(w*occupied_history(h,p) for w,p in classes)


def mixtures(out):
    out.mkdir(parents=True, exist_ok=True)
    psi = F(1,2)
    classes = [(F(1,2),F(1,10)), (F(1,2),F(9,10))]
    m1 = sum(w*p for w,p in classes)
    m2 = sum(w*p*p for w,p in classes)
    equivalent_psi, equivalent_p = psi*m1*m1/m2, m2/m1
    rows = []
    summary = []
    for k,n in [(2,400),(3,4000)]:
        counts = {}
        for bits in product("01", repeat=k):
            h = "".join(bits)
            count = n*probability(h,psi,classes)
            if count.denominator != 1:
                raise ArithmeticError("理论频数应为整数")
            counts[h] = int(count)
        csv_file(out/f"visits{k}.csv",["history","count"],counts.items())
        model = fit(summarize(counts))
        deviance = 0.0
        max_forecast_error = 0.0
        max_refit_error = 0.0
        for h,count in counts.items():
            obs = F(count,n)
            projected = probability(h,equivalent_psi,[(1,equivalent_p)])
            refit = probability(h,model["psi"],[(1,model["p"])])
            deviance += 2*count*log(float(obs)/refit)
            max_forecast_error = max(max_forecast_error,float(abs(obs-projected)))
            max_refit_error = max(max_refit_error,abs(float(obs)-refit))
            rows.append([k,h,n,count,str(obs),str(projected),float(obs-projected),refit,float(obs)-refit])
        summary.append([k,n,float(psi),str(equivalent_psi),str(equivalent_p),model["psi"],model["p"],
                        max_forecast_error,max_refit_error,max(0.,deviance)])
    csv_file(out/"predictions.csv",["k","history","sites","count","mixture_probability_exact",
        "two_visit_model_prediction_exact","forecast_difference","refit_probability","refit_difference"],rows)
    csv_file(out/"summary.csv",["k","sites","true_psi","two_visit_psi_exact","two_visit_p_exact",
        "refit_psi","refit_p","max_abs_forecast_difference","max_abs_refit_difference","refit_deviance"],summary)

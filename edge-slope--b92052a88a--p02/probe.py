"""V0 probe: emit raw fixed design and a paired low/high-noise experiment."""
import csv
import sys

from slope import curve, derivative, design_curve, local, risk, secant


def main():
    x = design_curve(.55)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["x","truth","method","kernel","derivative_weight","sigma","mean","mse"])
    for fit in (local(x,1,1,k=9),local(x,1,2,k=9),secant(x,1)):
        for sigma in (.005,.25):
            metrics = risk(fit,curve(x),derivative(1),sigma)
            for xi, yi, ki, wi in zip(x,curve(x),fit.kernel,fit.weights):
                writer.writerow((xi,yi,fit.method,ki,wi,sigma,metrics["mean"],metrics["mse"]))


if __name__ == "__main__":
    main()

"""Uniform two-patch cavity. Standalone baseline, no third-party libraries."""
import csv
import sys

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(("rho", "products", "J0", "residual_inf", "error_inf", "bound"))
for rho in (0.0, 0.5, 0.999):
    state = (0.0, 0.0)
    for product in range(1, 6):
        image = (1 + rho * state[1], 1 + rho * state[0])
        residual = max(abs(a-b) for a, b in zip(image, state))
        error = max(abs(1/(1-rho)-value) for value in state)
        writer.writerow((rho, product, state[0], residual, error, residual/(1-rho)))
        state = image

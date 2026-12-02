"""Compare published directional resistance estimates with their published sheet result.

Data are rounded central values from Table 2 of Oliveira et al. (2020).
https://doi.org/10.1038/s41598-020-72097-1 ; CC BY 4.0.
Units here are milliohms, which are preserved by the homogeneous equation.
"""
from decimal import Decimal as D
from sheet_ohms import solve

ROWS = [
    (5, "5.349", "0.0058", "3.243"),
    (20, "2.217", "0.1255", "3.220"),
    (45, "0.718", "0.699", "3.210"),
]


def compare():
    print("angle_deg,R2_mohm,R1_mohm,published_Rs_mohm_per_square,computed_mohm_per_square,delta_pct")
    for angle, large, small, reference in ROWS:
        computed = solve(D(large), D(small))
        gap = 100 * (computed / D(reference) - 1)
        print(f"{angle},{large},{small},{reference},{computed:.6f},{gap:+.4f}")


if __name__ == "__main__":
    compare()

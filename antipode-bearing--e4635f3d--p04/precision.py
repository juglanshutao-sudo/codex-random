"""Independent quadrature/shooting check of the two branches in the fixed witness."""
import argparse
import csv
import sys
import mpmath as mp


def solve(latitude, guess):
    """Auxiliary-sphere equations for the eastgoing routes (no PROJ calls)."""
    a = mp.mpf(6378137)
    f = 1/mp.mpf("298.257223563")
    e2 = f*(2-f)
    beta1, beta2 = [mp.atan((1-f)*mp.tan(mp.radians(phi))) for phi in (10, latitude)]
    target_lambda = mp.radians(mp.mpf("179.99"))

    def integrals(azimuth, arc, distance_only=False):
        alpha = mp.radians(azimuth)
        h = mp.sin(alpha)*mp.cos(beta1)            # Clairaut constant sin(alpha0)
        c = mp.sqrt(1-h*h)
        sigma1 = mp.atan2(mp.sin(beta1), mp.cos(beta1)*mp.cos(alpha))
        sigma2 = sigma1 + arc
        def ds(s):
            return mp.sqrt(1 + e2/(1-e2)*c*c*mp.sin(s)**2)
        if distance_only:
            return a*(1-f)*mp.quad(ds,[sigma1,sigma2])
        def omega(s):
            return mp.atan2(h*mp.sin(s),mp.cos(s))
        domega = (omega(sigma2)-omega(sigma1)) % (2*mp.pi)
        dlambda = domega-e2*h*mp.quad(lambda s: 1/(1+(1-f)*ds(s)),[sigma1,sigma2])
        return c*mp.sin(sigma2)-mp.sin(beta2), dlambda-target_lambda

    alpha, arc = mp.findroot(integrals,(mp.mpf(guess),mp.pi),tol=mp.eps*10000)
    residuals = integrals(alpha,arc)
    assert max(map(abs,residuals)) < mp.power(10,-mp.mp.dps+8), residuals
    return alpha,integrals(alpha,arc,True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--digits",type=int,default=45)
    args=parser.parse_args()
    if not 32<=args.digits<=100:
        parser.error("请选择 32 至 100 位十进制工作精度")
    mp.mp.dps=args.digits
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow(["lat2_deg","branch","azi1_deg","length_m","excess_over_shortest_m","work_digits"])
    shorter=[]
    for lat in ("-10.00001","-10","-9.99999"):
        north,south = [solve(mp.mpf(lat),guess) for guess in (1,179)]
        gap=north[1]-south[1]
        if lat=="-10":
            assert abs(gap)<mp.mpf("1e-22"),"symmetry tie"
        elif lat=="-10.00001":
            assert gap>2,"southern branch should win"
        else:
            assert gap< -2,"northern branch should win"
        best=min(north[1],south[1])
        shorter.append(best)
        for branch, (azimuth, length) in zip(("north","south"),(north,south)):
            writer.writerow([lat,branch,mp.nstr(azimuth,args.digits-6),mp.nstr(length,args.digits-6),
                             mp.nstr(length-best,args.digits-10),args.digits])
    assert mp.mpf("6e-10") < shorter[2]-shorter[0] < mp.mpf("7e-10")


if __name__=="__main__":
    main()

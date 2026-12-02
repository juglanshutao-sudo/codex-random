"""Initial ripple, before checking coverage or peeling propagation."""
import math
for k in (8, 24, 64):
    delta, c = .10, .10
    r = c * math.log(k/delta) * math.sqrt(k)
    m = min(k, max(1, math.floor(k/r)))
    rho = [1/k] + [1/(d*(d-1)) for d in range(2, k+1)]
    tau = [r/(k*d) if d < m else r*math.log(r/delta)/k if d == m else 0 for d in range(1, k+1)]
    p1 = (rho[0]+tau[0])/(sum(rho)+sum(tau))
    print(k, m, f'{r:.4f}', f'{p1:.4f}', f'{(1-.9*p1)**(2*k):.6f}', f'{(1-.9/k)**(2*k):.6f}')

"""Minimal bench check, reproducing the Novotný linear reference example."""
from decimal import Decimal as D

raw_initial, raw_current, wcf = map(D, ('13', '6', '1.04'))
original, current = raw_initial / wcf, raw_current / wcf
sg = 1 - D('0.002349') * original + D('0.006276') * current
assert round(sg, 5) == D('1.00685')
print(f'original={original:.4f} current={current:.4f} SG={sg:.8f}')

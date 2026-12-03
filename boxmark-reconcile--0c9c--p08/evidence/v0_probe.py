from string import ascii_uppercase
from itertools import product
values = dict(zip(ascii_uppercase,[i for i in range(10,39) if i%11]))
def residue(s):
    return sum((values[c] if c in values else int(c)) * 2**j for j,c in enumerate(s)) % 11
for s in ('MSCU4561810','MSCU9721961','CSQU3054383','CSQU3054384','MSCU8781170','MEDU8418200'):
    print(s, residue(s[:10]), s[-1], residue(s[:10])%10==int(s[-1]))
for d1,d2 in product('0123456789', repeat=2):
    raw = f'MSCU9721{d1}{d2}'
    if raw != 'MSCU972196' and residue(raw)%10 == 1:
        print("collision alternatives", raw+'1', 'MSCU9721961')
        break
for i in range(100):
    s=f'AAAU{i:06}'
    if residue(s)==10:
        print("fold",s+'0')
        break

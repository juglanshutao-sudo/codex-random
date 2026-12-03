"""V0: six sites, two unknown parent links, optional inter-branch leaf."""
from itertools import product
import json

cases = {
    '闸': ('100112', '212001', 5, '100114', '102014'),
    '印': ('112001', '203112', 3, '203412', '203412'),
    '灯': ('101011', '122100', 2, '104011', '124011'),
    '灰': ('100011', '200022', 5, '100014', '100011'),
}

def candidates(a, b, site):
    for cp, dp, leaf, donor in product('AB','ABC',[-1,0,1,2],'ABC'):
        if leaf == -1 and donor != 'A':
            continue
        branch = {'A':'A','B':'B','C':cp}
        if leaf >= 0 and branch[dp] == branch[donor]:
            continue
        rows = {'A':a, 'B':b}
        p = rows[cp]
        rows['C'] = p[:site] + '4' + p[site+1:]
        d = rows[dp]
        if leaf >= 0:
            i = 2 * leaf
            d = d[:i] + rows[donor][i:i+2] + d[i+2:]
        yield (cp,dp,leaf,donor if leaf >= 0 else None), (rows['C'], d)

if __name__ == '__main__':
    out = {}
    for name,(a,b,site,c,d) in cases.items():
        models = list(candidates(a,b,site))
        out[name] = {'observations':[a,b,c,d], 'models':len(models),
                     'matches':[m for m,obs in models if obs == (c,d)]}
    print(json.dumps(out, ensure_ascii=False, indent=2))

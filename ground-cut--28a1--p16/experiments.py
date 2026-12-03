"""穷举小型连通简单根图与单茎，对照计数、方向性掉落和独立短茎编码。"""
from collections import Counter
from fractions import Fraction
from itertools import combinations, product
import json
from game import Board, Solver
from verify import verify

def graph(pairs, colors):
    return dict(ground=['0'], edges=[dict(id=str(i),u=str(u),v=str(v),color=c)
                                     for i,((u,v),c) in enumerate(zip(pairs,colors))])

def short_stalk(word):
    """Berlekamp §2 的 LR 尾串补 1：正首段用一进制，异色后的尾串按二进制读。"""
    if not word:
        return Fraction(0)
    if word[0]=='R':
        return -short_stalk(''.join('R' if c=='B' else 'B' for c in word))
    lead = len(word) - len(word.lstrip('B'))
    if lead==len(word):
        return Fraction(lead)
    tail = word[lead+1:]
    bits = ''.join('1' if c=='B' else '0' for c in tail) + '1'
    return (lead-1) + Fraction(int(bits,2), 2**len(bits))

def reachable(pairs, n):
    seen = {0}
    for _ in range(n):
        for u,v in pairs:
            if u in seen or v in seen:
                seen.update([u,v])
    return len(seen)==n

def enumerate_graphs(max_edges):
    yield graph([],''), ()
    for m in range(1,max_edges+1):
        for n in range(2,m+2):
            for pairs in combinations(combinations(range(n),2),m):
                if reachable(pairs,n):
                    for colors in product('BR',repeat=m):
                        yield graph(pairs,colors), pairs

def main():
    counts = Counter()
    mismatch = Counter()
    by_color = {}
    count_pair, counter_support, mid_witness = None,None,None
    max_states = {}
    checked_states = 0
    values = {}
    for spec,pairs in enumerate_graphs(4):
        b = Board(spec)
        s = Solver(b)
        desc = s.describe(b.initial)
        m = len(pairs)
        report = dict(initial=b.initial, initially_fallen=[], initial_value=desc['value'], history=[],
                      turn='B', position=desc, visited=len(s.values), budget=s.budget)
        checked_states += verify(dict(format='ground-cut/1', graph=spec, first='B', play=[], report=report,
                                      states=[s.describe(mask) for mask in sorted(s.values)]))
        counts[m]+=1
        word = ''.join(e.color for e in b.edges)
        tally = word.count('B')-word.count('R')
        val = Fraction(desc['value'])
        values[pairs, word] = val
        sign = lambda x: (x>0)-(x<0)
        mismatch[m] += sign(tally) != sign(val)
        key=(m,tally)
        if key in by_color and by_color[key][0]*val<0 and count_pair is None:
            count_pair=[by_color[key][1], [pairs,word,str(val)]]
        if val:
            by_color.setdefault(key,(val,[pairs,word,str(val)]))
        if m not in max_states or len(s.values)>max_states[m]:
            max_states[m]=len(s.values)
        if counter_support is None:
            for i,(u,v) in enumerate(pairs):
                if u!=0:
                    continue
                for j,(x,y) in enumerate(pairs):
                    if i!=j and v in (x,y) and 0 not in (x,y) and desc['moves'][i]['next'] & (1<<j):
                        counter_support=dict(pairs=pairs,colors=word,cut=i,upper=j)
        if mid_witness is None and all(x is not None for x in desc['bounds'].values()):
            l,r=map(Fraction,desc['bounds'].values())
            if (l+r)/2 != val:
                mid_witness=dict(pairs=pairs,colors=word,interval=list(map(str,(l,r))),mid=str((l+r)/2),value=str(val))
    for (pairs,word),v in values.items():
        dual_word = word.translate(str.maketrans('BR','RB'))
        assert values[pairs,dual_word] == -v
    stalks=0
    for n in range(10):
        pairs=[(i,i+1) for i in range(n)]
        for chars in product('BR',repeat=n):
            word=''.join(chars)
            b=Board(graph(pairs,word))
            assert Solver(b).value(b.initial)==short_stalk(word), word
            stalks+=1
    assert count_pair and len(count_pair[0][0])==2
    assert counter_support and len(counter_support['pairs'])==3
    print('根=0；顶点编号固定；每个标号连通简单图遍历所有染色，同构允许重复。')
    print('边数 | 染色图数 | 红蓝计数差符号预测错误 | 最多访问状态')
    for m in sorted(counts):
        print(m,counts[m],mismatch[m],max_states[m],sep=' | ')
    print('最小同计数异胜者（边、颜色、局值）',json.dumps(count_pair))
    print('最小下剪上存（0-a-b 三点不同）',json.dumps(counter_support))
    print('第一个有限区间中点错误',json.dumps(mid_witness))
    print('独立闭包、父数检验和交替 minimax 全局面复算',checked_states,'；颜色互换检验',len(values))
    print('长度 0 至 9 的短茎外部编码全相符',stalks)
if __name__=='__main__':
    main()

from pathlib import Path
import collections, itertools, json, subprocess
out = Path(__file__).parent
levels = json.loads(subprocess.check_output(['node','-e','console.log(JSON.stringify(require("./levels")))']))
# Undirected graph of cell faces; an external port connects to a single local
# face. Union connectivity alone suffices, with no propagation of beams.
def signature(rows, layout):
    w=len(rows[0]); h=len(rows); parent={}
    def root(a):
        parent.setdefault(a,a)
        while a != parent[a]:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    def connect(a,b): parent[root(a)]=root(b)
    chars=iter(layout)
    for y,row in enumerate(rows):
        for x,v in enumerate(row):
            if v=='?': v=next(chars)
            pairs={'.':['NS','WE'], '/':['NW','SE'],chr(92):['NE','SW']}[v]
            for a,b in pairs: connect((x,y,a),(x,y,b))
            if x: connect((x-1,y,'E'),(x,y,'W'))
            if y: connect((x,y-1,'S'),(x,y,'N'))
    ports=([(x,0,'N') for x in range(w)] + [(w-1,y,'E') for y in range(h)]
         +[(x,h-1,'S') for x in reversed(range(w))]+[(0,y,'W') for y in reversed(range(h))])
    groups=collections.defaultdict(list)
    for i,face in enumerate(ports): groups[root(face)].append(i)
    assert all(len(s)==2 for s in groups.values())
    sig=[None]*len(ports)
    for i,j in groups.values(): sig[i]=j;sig[j]=i
    return sig
assert signature(['?'],'/')==[3,2,1,0]
assert signature(['?'],chr(92))==[1,0,3,2]
def graph_layers(level):
    rows=level['rows']; count=''.join(rows).count('?')
    layouts=list(map(''.join,itertools.product(('/',chr(92)), repeat=count)))
    sigs=[signature(rows,l) for l in layouts]
    initial=(1<<len(layouts))-1
    obs=[collections.defaultdict(int) for _ in sigs[0]]
    for i,sig in enumerate(sigs):
        for p,v in enumerate(sig): obs[p][v] |= 1<<i
    def ranking(active):
        scored=[]
        for p,outs in enumerate(obs):
            buckets=sorted((v,(active&m).bit_count()) for v,m in outs.items() if active&m)
            if len(buckets)>1: scored.append((max(n for v,n in buckets),p,buckets))
        return sorted(scored)
    pending=[initial]; visited={initial}
    hashes=[]
    # Explore all distinguishable observation sets, including probes a minimax
    # player would never choose. Score each port by the worst surviving bucket.
    import hashlib
    checksum=hashlib.sha256()
    while pending:
        active=pending.pop(); scores=ranking(active)
        hashes.append((active,scores))
        for _,p,buckets in scores:
            for v,_ in buckets:
                child=active & obs[p][v]
                assert child and child.bit_count()<active.bit_count()
                if child not in visited: visited.add(child);pending.append(child)
    for mask,scores in sorted(hashes):
        line=[str(mask), [[p,w,[[v,n] for v,n in b]] for w,p,b in scores]]
        checksum.update((json.dumps(line,separators=(',',':'))+'\n').encode())
    truth=sigs[layouts.index(level['answer'])]
    active=initial; play=[]
    while ranked:=ranking(active):
        worst,p,buckets=ranked[0]; v=truth[p]; active &= obs[p][v]
        play.append(dict(port=p,exit=v,worst=worst,count=active.bit_count()))
    equiv=[l for l,s in zip(layouts,sigs) if s==truth]
    assert len(equiv)==active.bit_count()
    return dict(rows=rows, layouts=layouts, sigs=sigs, states=[str(m) for m,_ in sorted(hashes)],
        ranking_hash=checksum.hexdigest(), play=play, solutions=equiv, alt=next(l for l,s in zip(layouts,sigs) if s!=truth))
expected=list(map(graph_layers,levels))
data=out/'oracle.json'
data.write_text(json.dumps(expected,separators=(',',':'))+'\n')
for l,k in zip(levels,expected):
    print(l['name'],len(k['sigs']),'assignments',len(k['states']),'reachable survivor sets',len(k['solutions']),'solutions;',k['ranking_hash'])
res=subprocess.run(['node',str(out/'compare.cjs'),str(data)],check=True)

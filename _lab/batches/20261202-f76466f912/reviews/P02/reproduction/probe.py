"""Compare the public graph command to independently enumerated stable partners."""
import itertools, json, pathlib, random, subprocess, sys, tempfile
engine = pathlib.Path(sys.argv[1]).resolve()/'lab.py'
rng = random.Random(43179)
with tempfile.TemporaryDirectory() as tmp:
    source = pathlib.Path(tmp,'case.json')
    for n in (2,3,4,5):
        for trial in range(12):
            people = list(range(n))
            a,b = tuple([rng.sample(people,n) for _ in people] for _ in (0,1))
            truth = set()
            for match in itertools.permutations(people):
                if all(b[w].index(match.index(w)) < b[w].index(m)
                       for m in people for w in a[m][:a[m].index(match[m])]):
                    truth.add(''.join(map(str,match)))
            source.write_text(json.dumps({'left':a,'right':b}))
            got=json.loads(subprocess.check_output([sys.executable,'-B',str(engine),'--input',str(source),'graph']))
            assert truth == set(got['states'])
            edges = [(e['source'],e['target']) for e in got['edges']]
            def paths(v):
                if v==got['end']: return 1
                return sum(paths(t) for s,t in edges if s==v)
            assert got['paths']==paths(got['start'])
        print('12 markets verified for n =',n)

import itertools,json,pathlib,subprocess,tempfile
fixture=pathlib.Path(__file__).with_name("cube6.json")
cmd=["python","-B","lab.py","--input",str(fixture)]
ops=list(itertools.permutations(range(3)))
with tempfile.TemporaryDirectory() as td:
    path=pathlib.Path(td)/"saved.json"
    for a,b in itertools.product(ops,repeat=2):
        g=json.loads(subprocess.check_output(cmd+["connect","--from",*map(str,a),"--to",*map(str,b)]))
        path.write_text(json.dumps(g))
        chk=json.loads(subprocess.check_output(cmd+["verify-route",str(path)]))
        perm=[b.index(i) for i in a]
        inv=sum(i>j for i,j in itertools.combinations(perm,2))
        assert chk["shortest"] and chk["inversion_distance"]==inv==g["swaps"]
    g=json.loads(subprocess.check_output(cmd+["connect","--from","0","1","2","--to","2","1","0"]))
    g["steps"][0]["end"]="BAD"
    path.write_text(json.dumps(g))
    q=subprocess.run(cmd+["verify-route",str(path)],capture_output=True,text=True)
    assert q.returncode!=0
    print("36 independently saved and reopened route-pair certificates match inversion distances; corruption",q.returncode,q.stderr.splitlines()[-1])

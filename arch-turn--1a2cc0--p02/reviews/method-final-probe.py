from energy import stationary_points
for s in (1,-1):
    for f in (.999,.9999,.99999,1.,1.05):
        states=stationary_points(.12,s*f)
        shallow=sorted((x['barrier'] for x in states if x['barrier'] is not None))
        print(s*f,[r['state'] for r in states],shallow[0] if shallow else None)

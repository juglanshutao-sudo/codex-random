from die import optimize, tables
freq={(2,7):180}
winners=[]
for i in range(3):
    start=[.05]*6
    start[i]=start[5-i]=.40
    result=optimize(tuple(start),freq,180)
    p=result['p'];winners.append(result['objective'])
    prob7=sum(p[a]*p[5-a] for a in range(6))
    print(i+1,round(result['objective'],8),round(prob7,6),round(p[0]**2,8),[round(x,4) for x in p])
assert max(winners)-min(winners)<1e-9

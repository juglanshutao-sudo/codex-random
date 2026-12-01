"""Two-ply exhaustive pilot on the original border skirmish. Empty = ., crater = #."""
from math import inf
ROWS=("....B..",".A...B.","..#....","..B.A..","....#..","....B..","..A....")
def distance(a,b):
    return max(abs(a//7-b//7),abs(a%7-b%7))
def options(s,side):
    for a,u in enumerate(s):
        if u!=side:continue
        for b,v in enumerate(s):
            d=distance(a,b)
            if v!='.' or d not in (1,2):continue
            t=list(s);t[b]=side
            if d==2:t[a]='.'
            enemy='B' if side=='A' else 'A'
            for i,ch in enumerate(t):
                if ch==enemy and distance(i,b)==1:t[i]=side
            yield (a,b),''.join(t)
def gap(s):
    return s.count('A')-s.count('B')
if __name__=='__main__':
    s=''.join(ROWS);out=[]
    for m,t in options(s,'A'):
        responses=list(options(t,'B'))
        out.append((m,gap(t),min((gap(u) for _,u in responses),default=gap(t))))
    greedy=max(out,key=lambda x:x[1]);safe=max(out,key=lambda x:x[2])
    print('rows',*ROWS,sep='\n')
    print('legal',len(out),'immediate-first',greedy,'two-ply-first',safe)
    print('best guaranteed reply gap',safe[2],'greedy guarantee',greedy[2])

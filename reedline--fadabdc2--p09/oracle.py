"""Independent one-turn capture-tree oracle. Coordinate strings, no game runtime."""
import json
from pathlib import Path
from string import ascii_lowercase
from itertools import product

def count_clears(white, black):
    def walk(at, enemies, visited, previous):
        if not enemies:
            return [()]
        paths = []
        x,y = at
        for dx,dy in product((-1,0,1),repeat=2):
            step=(dx,dy)
            dest=(x+dx,y+dy)
            if step in ((0,0),previous) or (dx*dy and (x+y)%2): continue
            if not (1<=dest[0]<=9 and 1<=dest[1]<=5) or dest in enemies|visited: continue
            for mode,anchor,sign in [('A',dest,1),('W',at,-1)]:
                nx,ny=anchor
                removed=set()
                while (nx+sign*dx,ny+sign*dy) in enemies:
                    nx+=sign*dx
                    ny+=sign*dy
                    removed.add((nx,ny))
                if not removed: continue
                for suffix in walk(dest,enemies-removed,visited|{dest},step):
                    paths.append((notation(at,dest,mode),*suffix))
        return paths
    def coord(s): return ascii_lowercase.index(s[0])+1,int(s[1])
    def notation(a,b,m): return ascii_lowercase[a[0]-1]+str(a[1])+"–"+ascii_lowercase[b[0]-1]+str(b[1])+m
    start=coord(white)
    return walk(start,set(map(coord,black)),{start},None)

if __name__=='__main__':
    for case in json.loads(Path(__file__).with_name('evidence').joinpath('studies.json').read_text()):
        result=count_clears(case['light'],case['dark'])
        assert result==[tuple(case['solution'])],(case,result)
        print(case['title'],'· unique one-turn clear ·',' '.join(result[0]))

# Independent synchronous coordinate-based solver on disjoint fixed random inputs.
import random,sys,json,gzip
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import sandpile
r=random.Random(73841)
num=0
for n in (2,3,4,5,7,9):
  for _ in range(30):
    board=[[r.randrange(4) for j in range(n)] for i in range(n)]
    site=(r.randrange(n),r.randrange(n))
    heights=[row[:] for row in board]
    heights[site[0]][site[1]]+=1
    fires=[[0]*n for i in range(n)]
    profile=[]
    while True:
      active={(i,j) for i in range(n) for j in range(n) if heights[i][j]>=4}
      if not active:break
      profile.append(len(active))
      for i,row in enumerate(heights):
        for j,h in enumerate(row):
          fires[i][j]+=(i,j) in active
          row[j]=h-4*((i,j) in active)+sum(q in active for q in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)))
    got=sandpile.replay({'grid':board,'sites':[list(site)]})['runs'][0]
    assert got['profile']==profile and got['final']==heights and got['odometer']==fires
    num+=1
print('independent exact profiles/terminals/odometers',num)
p=Path(sys.argv[2])
alias=json.load((p/'alias.json').open())['records']
print('coincident snapshots for seeds -17,17',sum(a['board_sha256']==b['board_sha256'] for a,b in zip(alias[:24],alias[24:])), 'of',24)
for name in ('reg','holdout'):
    d=json.load(gzip.open(p/(name+'.json.gz')))
    print(name,[(x['side'],x['categories']['discordant'],x['comparable']) for x in d['by_size']])

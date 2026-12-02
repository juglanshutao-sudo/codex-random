import sys,itertools,math,random,json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import keyhand as kh
words=['E','T','A','N','I']; marks={'E':'.','T':'-','A':'.-','N':'-.','I':'..'}
model=kh.fit(json.load(open('examples/train.json'))); k=model['classes']; rr=random.Random(55)
for case in range(45):
 m=1+case%5;ms=[rr.uniform(60,330) for _ in range(2*m-1)]
 scores={}
 for size in range(1,m+1):
  for phrase in itertools.product(words,repeat=size):
   if sum(len(marks[w]) for w in phrase)!=m:continue
   kinds=[]
   for wi,w in enumerate(phrase):
    if wi:kinds.append('word')
    for ai,a in enumerate(marks[w]):
     if ai:kinds.append('inner')
     kinds.append('dot' if a=='.' else 'dash')
   logl=sum(-math.log(x*p['sigma']*math.sqrt(2*math.pi))-(math.log(x)-p['mu'])**2/(2*p['sigma']**2) for x,c in zip(ms,kinds) for p in [k[c]])
   scores[' '.join(phrase)]=logl
 high=max(scores.values());total=sum(math.exp(v-high) for v in scores.values())
 out=kh.decode(model,ms,words,top=5)
 assert out['choices'][0]['text']==max(scores,key=scores.get)
 for rec in out['choices']: assert abs(rec['share']-math.exp(scores[rec['text']]-high)/total)<1e-10
print('45 exhaustive dictionary lattices: winners and top-5 shares agree')

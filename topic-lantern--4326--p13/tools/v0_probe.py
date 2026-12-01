import json, numpy as np
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from scipy.optimize import nnls
data=[json.loads(s) for s in open('fixtures/federalist.jsonl')]
train=[r['text'] for r in data if r['split']=='train']
test=[r['text'] for r in data if r['split']=='holdout']
vec=TfidfVectorizer(stop_words='english',min_df=2,max_features=1600,sublinear_tf=True,token_pattern=r'(?u)\b[a-z]{3,}\b')
x=vec.fit_transform(train); y=vec.transform(test).toarray()
print('train',x.shape,'holdout',y.shape)
for k in (1,6):
 model=NMF(n_components=k,init='random',max_iter=700,random_state=1301,tol=.0002).fit(x)
 e=[nnls(model.components_.T,v)[1] for v in y]
 print(k, 'relative_holdout_error', np.linalg.norm(e)/np.linalg.norm(y),'iterations',model.n_iter_)
 for row in model.components_: print(' '.join(vec.get_feature_names_out()[row.argsort()[-7:][::-1]]))

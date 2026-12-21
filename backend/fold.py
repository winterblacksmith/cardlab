"""Fit a logistic opponent model with full-batch Newton updates."""
import numpy as np
import json
from pathlib import Path
def data(name):
    d=np.loadtxt('/tmp/cardlab-'+name+'.csv',delimiter=',')
    return d[:,:-1],d[:,-1]
x,y=map(np.concatenate,zip(data('tight'),data('loose')))
z,t=data('test')
w=np.zeros(x.shape[1])
def sigmoid(x):
    return 1/(1+np.exp(-x))
for _ in range(12):
    p=sigmoid(x@w)
    h=x.T@(x*(p*(1-p))[:,None])
    w-=np.linalg.solve(h+np.eye(len(w)),x.T@(p-y)+w)
print('train',len(y),'test',len(t),'test fold rate',t.mean())
for name,p in [('constant',np.full_like(t,y.mean())),('logistic',sigmoid(z@w))]:
    print(name,'Brier',np.mean((p-t)**2),'log loss',-np.mean(t*np.log(p)+(1-t)*np.log1p(-p)))
Path(__file__).with_name('fold.json').write_text(json.dumps(w.tolist()))

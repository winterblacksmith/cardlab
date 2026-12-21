"""Independent shuffled shoes, one opening decision per shoe. NumPy MLP or PyTorch sequence model."""
from concurrent.futures import ThreadPoolExecutor
import random
import sys
from pathlib import Path
import numpy as np
from app.blackjack import Table, total, value
from app.cards import DECK
from app.native import advise

ROOT=Path(__file__).resolve().parents[1]/'models'
ROOT.mkdir(exist_ok=True)
ACTIONS=('stand','hit','double')


def features(v):
    low=sum(map(value,v['player']))
    p=total(v['player'])
    up=value(v['dealer'][0])
    return [float(i==p) for i in range(4,21)]+[float(i==up) for i in range(1,11)]+[
        float(p!=low)]+[n/(16 if i==9 else 4) for i,n in enumerate(v['unseen'])]


def example(seed):
    rng=random.Random(seed)
    cards=list(DECK)
    while True:
        rng.shuffle(cards)
        t=Table(cards)
        seen=[]
        for _ in range(rng.randrange(5)):
            if len(t.shoe)<26:
                break
            v=t.deal()
            if v['moves']:
                t.act('stand')
            seen.extend(map(value,t.player+t.dealer))
        if len(t.shoe)<26:
            continue
        v=t.deal()
        if v['moves']:
            break
    # Separate token ranges distinguish discards, player cards and dealer.
    seq=seen+[10+value(c) for c in v['player']]+[20+value(v['dealer'][0])]
    target=advise(v)
    return features(v),[0]*(30-len(seq))+seq,[target[k] for k in ACTIONS]


def data():
    path=ROOT/'samples.npz'
    if not path.exists():
        with ThreadPoolExecutor(4) as pool:
            x,tokens,y=zip(*pool.map(example,range(10_000)))
        np.savez_compressed(path,x=np.array(x,np.float32),tokens=np.array(tokens),
                            y=np.array(y,np.float32))
    with np.load(path) as z:
        return z['x'],z['tokens'],z['y']


def mlp(x,y):
    rng=np.random.default_rng(42)
    def init(a,b):
        return (rng.normal(size=(a,b))*np.sqrt(2/a)).astype(np.float32)
    params=[init(x.shape[1],64),np.zeros(64,np.float32),init(64,3),np.zeros(3,np.float32)]
    w,b,u,d=params
    m=[np.zeros_like(p) for p in params]
    v=[np.zeros_like(p) for p in params]
    step=0
    for epoch in range(45):
        for idx in np.array_split(rng.permutation(len(y)),64):
            step+=1
            h=np.maximum(x[idx]@w+b,0)
            grad=2*(h@u+d-y[idx])/y[idx].size
            hidden=(grad@u.T)*(h>0)
            gradients=[x[idx].T@hidden,hidden.sum(0),h.T@grad,grad.sum(0)]
            for i,(p,g) in enumerate(zip(params,gradients)):
                m[i]=.9*m[i]+.1*g
                v[i]=.999*v[i]+.001*g*g
                p-=.003*(m[i]/(1-.9**step))/(np.sqrt(v[i]/(1-.999**step))+1e-8)
    np.savez(ROOT/'mlp.npz',w=w,b=b,u=u,d=d)
    return np.maximum(x[len(y):]@w+b,0)@u+d


def attention(tokens,y):
    import torch
    from torch import nn
    torch.manual_seed(42)
    torch.set_num_threads(4)
    class Advisor(nn.Module):
        def __init__(self):
            super().__init__()
            self.embed=nn.Embedding(31,48,padding_idx=0)
            self.pos=nn.Parameter(torch.randn(30,48)*.02)
            self.layers=nn.TransformerEncoder(nn.TransformerEncoderLayer(
                48,4,96,dropout=.05,batch_first=True),2,enable_nested_tensor=False)
            self.out=nn.Linear(48,3)

        def forward(self,t):
            h=self.layers(self.embed(t)+self.pos,src_key_padding_mask=t.eq(0))
            return self.out(h[:,-1])
    model=Advisor()
    opt=torch.optim.AdamW(model.parameters(),lr=.001)
    t=torch.as_tensor(tokens,dtype=torch.long)
    labels=torch.from_numpy(y)
    for epoch in range(20):
        for idx in torch.randperm(len(y)).split(128):
            opt.zero_grad()
            loss=nn.functional.mse_loss(model(t[idx]),labels[idx])
            loss.backward()
            opt.step()
    torch.save(model.state_dict(),ROOT/'attention.pt')
    model.eval()
    with torch.no_grad():
        return model(t[len(y):]).numpy()


if __name__=='__main__':
    x,tokens,y=data()
    n=8000
    mode=sys.argv[1] if len(sys.argv)>1 else 'mlp'
    pred=attention(tokens,y[:n]) if mode=='attention' else mlp(x,y[:n])
    test=y[n:]
    choice=pred.argmax(1)
    regret=test.max(1)-test[np.arange(len(test)),choice]
    print(mode,'8000 training shoes, 2000 held-out shoes')
    print('Action agreement %.2f%%, mean regret %.6f chips, EV MAE %.6f' %
          (100*(choice==test.argmax(1)).mean(),regret.mean(),np.abs(pred-test).mean()))

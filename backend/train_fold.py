"""Fit a small fold classifier. Run node backend/sim.cjs data first."""
from pathlib import Path
import json
import numpy as np
import torch
from torch import nn

base = Path(__file__).parent
torch.manual_seed(42)
torch.set_num_threads(1)
print('torch',torch.__version__, 'numpy',np.__version__)
def read(name):
    return torch.tensor(np.loadtxt('/tmp/cardlab-'+name+'.csv',delimiter=','),dtype=torch.float32)

train=torch.cat([read('tight'),read('loose')])
# Drop the intercept column. Each Linear layer already has its own bias.
net=nn.Sequential(nn.Linear(8,32),nn.ReLU(),nn.Linear(32,16),nn.ReLU(),nn.Linear(16,1))
opt=torch.optim.AdamW(net.parameters(),lr=.003)
loss=nn.BCEWithLogitsLoss()
for epoch in range(20):
    for ids in torch.randperm(len(train)).split(1024):
        batch=train[ids]
        opt.zero_grad()
        error=loss(net(batch[:,1:-1]).flatten(),batch[:,-1])
        error.backward()
        opt.step()

net.eval()
torch.save(net.state_dict(),base.parent/'models/fold.pt')
layers=[dict(w=m.weight.tolist(),b=m.bias.tolist()) for m in net if isinstance(m,nn.Linear)]
(base/'fold_net.json').write_text(json.dumps(layers))
test=read('test')
x,y=test[:,:-1],test[:,-1]
print('train', len(train),'test',len(test))
with torch.inference_mode():
    p=net(x[:,1:]).flatten().sigmoid()
    baseline=(x@torch.tensor(json.loads((base/'fold.json').read_text()))).sigmoid()
    for name,v in [('constant',torch.full_like(y,train[:,-1].mean())),('logistic',baseline),('neural',p)]:
        print(name,'Brier',((v-y)**2).mean().item(),'log loss',nn.functional.binary_cross_entropy(v,y).item())
    sample=torch.tensor([[.25,1,0,0,0,0,.4,np.log(5)/5]],dtype=torch.float32)
    print('Example raise to 4',net(sample).sigmoid().item())
    (base/'fold_checks.json').write_text(json.dumps([[a.tolist(),b.item()] for a,b in zip(x[::500],p[::500])]))

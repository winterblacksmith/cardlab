from pathlib import Path
import json
import numpy as np
from app.native import river
base=Path(__file__).resolve().parent
from page import page
s=page().replace('<html lang="en">', '<html lang="en">\n<meta name="generator" content="CardLab build_offline.py">')
with np.load(base.parent/'models/mlp.npz') as m:
    weights=json.dumps({k:m[k].tolist() for k in m})
eq=river(['As','Ah'],'Kc 7d 4h 2s 9c'.split(),90,30)['equity']
js=f'const model={weights}, uniformEquity={eq}\n'+(base/'offline.js').read_text()
s=s[:s.index('async function api')]+js+s[s.index('let busy='):]
(base.parent/'CardLab.html').write_text(s.replace('C++20 engine','Offline · JavaScript solver · Precomputed uniform river equity'))

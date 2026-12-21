from pathlib import Path
from .native import advise


def analysis(view):
    if not view['moves']:
        return {}
    result={'exact':advise(view)}
    checkpoint=Path(__file__).resolve().parents[2]/'models/mlp.npz'
    if len(view['player'])==2 and checkpoint.exists():
        try:
            import numpy as np
            from train import features,ACTIONS
        except ImportError:
            return result
        with np.load(checkpoint) as model:
            pred=np.maximum(np.array(features(view),np.float32)@model['w']+model['b'],0)@model['u']+model['d']
        result['mlp']={k:float(a) for k,a in zip(ACTIONS,pred) if k in view['moves']}
    return result

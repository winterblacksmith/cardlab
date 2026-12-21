"""C ABI for the C++ kernels. No third party dependencies."""
import ctypes as c
import math
from pathlib import Path
from .cards import DECK, validate
from .blackjack import value, total

lib = c.CDLL(str(Path(__file__).with_name('libcardlab.so')))
lib.blackjack.argtypes = [c.POINTER(c.c_int)] + [c.c_int]*6 + [c.c_uint64,c.POINTER(c.c_double)]
lib.blackjack.restype = c.c_int
lib.equity.argtypes = [c.c_uint64,c.c_uint64,c.POINTER(c.c_double)]
lib.equity.restype = c.c_double


def advise(view, trials=0, workers=1, seed=42):
    """Use only active Table.view() snapshots. Trials force stand after a single hit."""
    if view['state']!='playing' or len(view['dealer'])!=1:
        raise ValueError('Expected a live hand')
    player = view['player']
    up = value(view['dealer'][0])
    validate(tuple(player)+tuple(view['dealer']))
    if total(player)>=21 or bool(view['negative_peek']) != (up in (1,10)):
        raise ValueError('Invalid peek or total')
    counts = view['unseen']
    if len(counts)!=10 or any(type(n)!=int or not 0<=n<=16 for n in counts):
        raise ValueError('Invalid shoe')
    if not 0<=trials<2**31 or not 1<=workers<=64:
        raise ValueError('Invalid trials or workers')
    out = (c.c_double*3)()
    dbl = 'double' in view['moves']
    error = lib.blackjack((c.c_int*10)(*counts),sum(map(value,player)),
                          any(value(x)==1 for x in player),up,dbl,trials,workers,seed,out)
    if error:
        raise ValueError(f'Unsupported shoe or computation error {error}')
    result = {'stand':out[0], 'hit_then_stand' if trials else 'hit':out[1]}
    if dbl:
        result['double']=out[2]
    return result


def river(hero, board, pot, call, weights=None):
    hero, board = tuple(hero),tuple(board)
    validate(hero+board)
    if len(hero)!=2 or len(board)!=5 or not 0<call<=pot<math.inf:
        raise ValueError('Invalid river')
    mask = lambda cards: sum(1<<DECK.index(x) for x in cards)
    buf = None
    combos = 990
    if weights is not None:
        buf = (c.c_double*(52*52))()
        combos = 0
        for pair,w in weights.items():
            validate(pair)
            if len(pair)!=2 or not math.isfinite(w) or w<0:
                raise ValueError('Invalid range')
            if w and not set(pair).intersection(hero+board):
                i,j = sorted(map(DECK.index,pair))
                buf[i*52+j]+=w
                combos+=1
    eq = lib.equity(mask(hero),mask(board),buf)
    if not 0<=eq<=1:
        raise ValueError('Empty or invalid range')
    ev=eq*(pot+call)-call
    return dict(combos=combos,equity=eq,break_even=call/(pot+call),call_ev=ev,
                fold_ev=0,action='either' if abs(ev)<1e-10 else 'call' if ev>0 else 'fold')

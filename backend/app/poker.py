from collections import Counter
from itertools import combinations
from math import isfinite
from .cards import DECK, RANKS, validate


def five(cards):
    ranks = Counter(RANKS.index(c[0])+2 for c in cards)
    groups = sorted(((n,r) for r,n in ranks.items()), reverse=True)
    counts, high = zip(*groups)
    flush = len({c[1] for c in cards}) == 1
    straight = 5 if high == (14,5,4,3,2) else (
        high[0] if len(high)==5 and high[0]-high[-1]==4 else 0)
    if straight and flush:
        return (8,straight)
    if counts[0]==4:
        return (7,*high)
    if counts==(3,2):
        return (6,*high)
    if flush:
        return (5,*high)
    if straight:
        return (4,straight)
    return ({3:3,2:counts.count(2),1:0}[counts[0]],*high)


def best(cards):
    return max(map(five, combinations(cards,5)))


def river(hero, board, pot, call, weights=None):
    """Heads up, no rake. Pot includes villain's bet. Weights map card pairs to mass."""
    hero, board = tuple(hero), tuple(board)
    validate(hero+board)
    if len(hero)!=2 or len(board)!=5 or not (0 < call <= pot < float('inf')):
        raise ValueError('Need two cards, five board cards and 0 < call <= pot')
    known = set(hero+board)
    ranges = ((pair,1) for pair in combinations([c for c in DECK if c not in known],2))
    score = best(hero+board)
    win = tie = mass = combos = 0
    for pair,w in (ranges if weights is None else weights.items()):
        validate(pair)
        if len(pair)!=2 or not isfinite(w) or w<0:
            raise ValueError('Invalid range')
        if known.intersection(pair) or not w:
            continue
        opponent = best(tuple(pair)+board)
        win += w*(score>opponent)
        tie += w*(score==opponent)
        mass += w
        combos += 1
    if not mass:
        raise ValueError('No possible opponent hands')
    equity = (win+tie/2)/mass
    ev = equity*(pot+call)-call
    return dict(combos=combos,equity=equity,break_even=call/(pot+call),
                call_ev=ev,fold_ev=0,action='either' if abs(ev)<1e-10 else
                'call' if ev>0 else 'fold')

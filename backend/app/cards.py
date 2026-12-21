RANKS = '23456789TJQKA'
DECK = tuple(r+s for r in RANKS for s in 'cdhs')


def validate(cards):
    if len(set(cards)) != len(cards) or not set(cards) <= set(DECK):
        raise ValueError('Use unique cards like As, Td, 2c')

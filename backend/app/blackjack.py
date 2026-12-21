from random import SystemRandom
from .cards import DECK, RANKS, validate


def value(card):
    return 1 if card[0] == 'A' else min(10, RANKS.index(card[0])+2)


def total(cards):
    low = sum(map(value, cards))
    return low + 10 if low <= 11 and any(c[0]=='A' for c in cards) else low


def next_draw(unseen, up):
    """Buckets A through ten. During play a dealer peek always ruled out blackjack."""
    forbidden = {1:10, 10:1}.get(value(up))
    eligible = sum(n for i,n in enumerate(unseen,1) if i != forbidden)
    return tuple((n - (n/eligible if i != forbidden else 0))/(sum(unseen)-1)
                 for i,n in enumerate(unseen,1))


class Table:
    def __init__(self, prefix=()):
        validate(prefix)
        self.shoe = list(prefix) + [c for c in DECK if c not in prefix]
        if not prefix:
            SystemRandom().shuffle(self.shoe)
        self.balance = 200  # integer half-chips, debited at settlement
        self.state = 'idle'
        self.player, self.dealer = [], []
        self.net = self.stake = 0

    def deal(self, bet=1):
        if type(bet) is not int or not 1 <= bet <= self.balance // 2:
            raise ValueError("Choose a whole chip amount within your balance")
        if self.state == 'playing' or self.balance < 2:
            raise ValueError('Finish hand or reset table')
        if len(self.shoe) < 26:
            self.shoe = list(DECK)
            SystemRandom().shuffle(self.shoe)
        self.player, self.dealer = self.shoe[:4:2], self.shoe[1:4:2]
        del self.shoe[:4]
        self.state, self.stake, self.net = 'playing', 2*bet, 0
        p, d = total(self.player)==21, total(self.dealer)==21
        if p or d:
            self._finish(0 if p and d else 3*bet if p else -2*bet)
        return self.view()

    def _finish(self, net):
        self.net = net
        self.balance += net
        self.state = 'settled'

    def view(self):
        active = self.state == 'playing'
        shown = self.dealer[:1] if active else self.dealer
        unseen = self.shoe + (self.dealer[1:] if active else [])
        counts = tuple(sum(value(c)==i for c in unseen) for i in range(1,11))
        moves = ['hit','stand'] if active else []
        if active and len(self.player)==2 and self.balance >= 2*self.stake:
            moves.append('double')
        return dict(state=self.state, player=tuple(self.player), dealer=tuple(shown),
                    stake=self.stake//2, chips=self.balance/2, net=self.net/2, moves=moves, unseen=counts,
                    negative_peek=active and value(shown[0]) in (1,10),
                    probabilities=next_draw(counts,shown[0]) if active else ())

    def act(self, move):
        if move not in self.view()['moves']:
            raise ValueError('Illegal move')
        if move == 'double':
            self.stake *= 2
        if move != 'stand':
            self.player.append(self.shoe.pop(0))
        p = total(self.player)
        if p > 21:
            self._finish(-self.stake)
        elif move != 'hit' or p == 21:
            while total(self.dealer) < 17:
                self.dealer.append(self.shoe.pop(0))
            d = total(self.dealer)
            self._finish(self.stake if d>21 or p>d else 0 if p==d else -self.stake)
        return self.view()

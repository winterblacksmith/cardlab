import random
import unittest
from app import native, poker
from app.cards import DECK
from app.blackjack import Table, value


def reference(v):
    """Independent hole-first enumeration for a hard 16. All safe hits reach 17+."""
    def dealer(cards, low, ace, player):
        score = low+10 if ace and low<=11 else low
        if score>=17:
            return 1 if score>21 or score<player else -int(score>player)
        return sum(w*dealer(remove(cards,r),low+r,ace or r==1,player)
                   for r,w in enumerate(cards) if w)/sum(cards)

    def remove(cards,r):
        new=cards.copy()
        new[r]-=1
        return new

    cards = [0,*v['unseen']]
    up = value(v['dealer'][0])
    stand = hit = mass = 0
    for hole,w in enumerate(cards):
        if not w or {hole,up}=={1,10}:
            continue
        rem = remove(cards,hole)
        mass+=w
        soft=1 in (up,hole)
        stand+=w*dealer(rem,up+hole,soft,16)
        for r,k in enumerate(rem):
            if k:
                hit+=w*k*(-1 if r>5 else dealer(remove(rem,r),up+hole,soft,16+r))/sum(rem)
    return stand/mass,hit/mass


class Native(unittest.TestCase):
    def test_peek_and_value(self):
        for up in ['Td','Ad','7d']:
            v=Table(['Ts',up,'6s','4s']).deal()
            a=native.advise(v)
            stand,hit=reference(v)
            self.assertAlmostEqual(a['stand'],stand)
            self.assertAlmostEqual(a['hit'],hit)
            self.assertAlmostEqual(a['double'],2*hit)

    def test_hidden_card(self):
        self.assertEqual(*[native.advise(Table(['Ts','Td','6s',h]).deal()) for h in ['2c','4d']])

    def test_simulation(self):
        for prefix in ['As 5c Ad 7h','Ts Td 6s 4s','5s Ac 6s 4h']:
            v=Table(prefix.split()).deal()
            a=native.advise(v)
            b=native.advise(v,200000,1)
            self.assertEqual(b,native.advise(v,200000,4))
            for action in ['stand','double']:
                self.assertAlmostEqual(a[action],b[action],delta=.015)
            self.assertGreaterEqual(a['hit']+1e-10,a['double']/2)

    def test_no_double(self):
        t=Table('2s 6d 2d Qc 5h'.split())
        t.deal()
        self.assertNotIn('double',native.advise(t.act('hit')))
        with self.assertRaises(ValueError):
            native.advise(t.act('stand'))

    def test_poker(self):
        rng=random.Random(42)
        for i in range(450):
            cards=rng.sample(DECK,11)
            weights=None if i<5 else {tuple(cards[7:9]):2,tuple(cards[9:]):1,tuple(cards[:2]):10}
            args=cards[:2],cards[2:7],90,30,weights
            self.assertEqual(poker.river(*args),native.river(*args))
        board='As Ks Qs Js Ts'.split()
        self.assertEqual(native.river(['2c','3d'],board,10,5)['equity'],.5)

    def test_long_hand(self):
        prefix='As Th Ac 7s Ad Ah 2c 2s 2d 2h 3s 3c'.split()
        t=Table(prefix)
        t.shoe=t.shoe[:26]
        v=t.deal()
        for _ in range(8):
            v=t.act('hit')
        self.assertEqual(sum(v['unseen']),15)
        self.assertIn('stand',native.advise(v))

import unittest
from app.blackjack import Table, total
from app.poker import river, five


class Blackjack(unittest.TestCase):
    def test_naturals(self):
        for cards, net in [('As 2s Ts 9d',1.5),('As Ah Ts Kd',0),('3s Ah Ts Kd',-1)]:
            self.assertEqual(Table(cards.split()).deal()['net'],net)

    def test_peek(self):
        a = Table('Ts Td 6s 4s'.split()).deal()
        b = Table('Ts Td 6s 3s'.split()).deal()
        self.assertEqual(a,b)
        self.assertAlmostEqual(sum(a['probabilities']),1)
        self.assertAlmostEqual(a['probabilities'][0],4/48)

    def test_double(self):
        for card,net in [('Tc',2),('2c',-2)]:
            t = Table(['5s','Th','6s','8d',card])
            t.deal()
            self.assertEqual(t.act('double')['net'],net)
            with self.assertRaises(ValueError):
                t.act('stand')

    def test_soft(self):
        self.assertEqual(total(['As','Ad','9h']),21)
        t = Table('Ts Ah 7s 6h'.split())
        t.deal()
        self.assertEqual(t.act('stand')['net'],0)
        self.assertEqual(sum(t.deal()['unseen']),45)

    def test_bust(self):
        t = Table('Ts 5h 6s 7d Kc'.split())
        t.deal()
        self.assertEqual(t.act('hit')['net'],-1)
        self.assertEqual(len(t.dealer),2)

    def test_shuffle(self):
        t = Table()
        t.shoe = t.shoe[:25]
        t.deal()
        self.assertEqual(len(t.shoe),48)


class Poker(unittest.TestCase):
    def test_wheel(self):
        self.assertEqual(five('Ac 2s 3c 4d 5c'.split()),(4,5))

    def test_split(self):
        r = river(['2h','3d'],'As Ks Qs Js Ts'.split(),30,30)
        self.assertEqual((r['combos'],r['equity'],r['call_ev']),(990,.5,0))

    def test_range(self):
        args = (['As','Ah'],'Kc 7d 4h 2s 9c'.split(),90,30)
        self.assertEqual(river(*args)['action'],'call')
        r = river(*args,{('Ks','Kd'):9,('Qs','Qd'):1,('As','Ad'):100})
        self.assertEqual((r['action'],r['call_ev']),('fold',-18))

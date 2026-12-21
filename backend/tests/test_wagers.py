import unittest
from app.blackjack import Table


class Bets(unittest.TestCase):
    def test_naturals(self):
        for prefix,net in [('As 4d Ts 8h',7.5),('Ts Ah 8c Kd',-5),('As Ad Ts Kh',0)]:
            v=Table(prefix.split()).deal(5)
            self.assertEqual((v['stake'],v['net'],v['chips']),(5,net,100+net))

    def test_double(self):
        for card,net in [('Tc',100),('2c',-100)]:
            t=Table(['5s','Th','6s','8d',card])
            self.assertIn('double',t.deal(50)['moves'])
            v=t.act('double')
            self.assertEqual((v['stake'],v['net'],v['chips']),(100,net,100+net))

    def test_limits(self):
        t=Table('Ts 9s 6d 8c 8s'.split())
        for invalid in [None,True,0,-1,1.5,'5',101]:
            with self.assertRaises(ValueError):
                t.deal(invalid)
        self.assertEqual(len(t.shoe),52)
        self.assertNotIn('double',t.deal(100)['moves'])
        with self.assertRaises(ValueError):
            t.act('double')
        self.assertEqual(t.act('hit')['chips'],0)

    def test_next_hand(self):
        t=Table('Ts 9s 9d 8c 8s Td 9h 7s'.split())
        t.deal(13)
        self.assertEqual(t.act('stand')['chips'],113)
        t.deal(37)
        self.assertEqual(t.act('stand')['chips'],113)

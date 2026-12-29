"""Palvelimen testit: python3 palvelin/testit.py. Mitään ei avata verkkoon."""
import random, time, unittest
import server as s


class Testit(unittest.TestCase):
    def setUp(self):
        s.BOTTI = s.TIKKI = s.ARMO = 0
        oma = s.bot_move
        self.addCleanup(setattr, s, 'bot_move', oma)

    def test_kokonaiset_pelit(self):
        s.bot_move = lambda g, p: random.choice(s.legal(g['hands'][p], g['trick']))
        for n in (3, 4, 5):
            h = s.Huone()
            t = [h.liity('P', None) for _ in range(2)]
            self.assertEqual([x['name'] for x in h.seats], ['P', 'P 2'])
            h.aloita(n, [1, 3, 3], False)
            yht = 0
            for _ in range(5000):
                g = h.g
                self.assertEqual(sorted(sum(g['hands'], []) + g['played']), s.full_deck(n))
                if g['phase'] == 'over':
                    break
                if g['phase'] == 'round':
                    yht += 9 + 5 + 1 + 3 + 3
                    self.assertEqual(sum(g['totals']), yht)
                    h.jatka(g['id'], g['round'])
                elif g['phase'] == 'play' and g['turn'] < 2:
                    p = g['turn']
                    h.pelaa(t[p], s.legal(g['hands'][p], g['trick'])[0], len(g['played']))
                else:
                    h.tikitys()
            self.assertEqual((h.g['phase'], h.g['round']), ('over', 6))

    def test_huijaus_ja_nakyma(self):
        h = s.Huone()
        t = [h.liity(x, None) for x in ('<b>A', 'B', 'C', 'D')]
        self.assertEqual(h.seats[0]['name'], 'bA')
        h.aloita(4, [1, 3, 3], False)
        p, ennen = h.g['turn'], str(h.g)
        for c in (99, None, 'x', True, 31.0):
            h.pelaa(t[p], c, 0)
        h.pelaa(t[p], s.START, 1)                    # vanhentunut siirto
        h.pelaa(t[(p + 1) % 4], h.g['hands'][(p + 1) % 4][0], 0)
        self.assertEqual(str(h.g), ennen)
        for i in range(4):
            v = h.nakyma(i)
            self.assertEqual(v['mine'], h.g['hands'][i])
            self.assertEqual(v['left'], [10] * 4)
            self.assertNotIn('hands', v)
            for x in t:
                self.assertNotIn(x, str(v))
        h.pelaa(t[p], s.START, 0)
        self.assertEqual(h.g['played'], [s.START])
        with self.assertRaises(s.Virhe):
            h.liity('E', None)
        self.assertEqual(h.liity('A', t[0]), t[0])
        h.poistu(1)
        self.assertTrue(h.seats[1]['bot'])
        h.liity('E', None)
        self.assertEqual(h.seats[1]['name'], 'E')

    def test_botti(self):
        for n in (3, 4, 5):
            g = s.new_game(n, [5, 1, 3, 3], n == 4)
            while g['phase'] != 'round':
                if g['phase'] == 'trick':
                    s.end_trick(g)
                    continue
                a = time.time()
                c = s.bot_move(g, g['turn'], .02)
                self.assertLess(time.time() - a, 2)
                s.play(g, c)


if __name__ == '__main__':
    unittest.main()

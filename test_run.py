import unittest
from run import BASE,analyse,read_csv,rank,spearman
class FloodTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=list(read_csv((BASE/'source.csv').read_bytes()))
    def test_release(self):
        d,s=analyse(self.data)
        self.assertEqual((len(d),s['matched_full'],s['unmatched_ea']),(296,295,['Isles of Scilly']))
        self.assertAlmostEqual(s['spearman_high_vs_12m'],.2854)
        self.assertAlmostEqual(s['spearman_high_vs_12m_excluding_london'],.1184)
        self.assertEqual(next(r['code'] for r in d if r['ea_area']=='North Gloucestershire'),'E07000083')
    def test_rank_ties(self):
        self.assertEqual(rank([20,5,20,1]),[3.5,2,3.5,1])
        self.assertEqual(spearman([1,2,3],[9,4,1]),-1)
    def test_duplicate(self):
        with self.assertRaises(ValueError):analyse(self.data+[self.data[0]])
    def test_invalid_share(self):
        d=[dict(r) for r in self.data];d[0]['high_pct']='102'
        with self.assertRaises(ValueError):analyse(d)

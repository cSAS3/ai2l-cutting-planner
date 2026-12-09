import unittest, itertools, random, math
from pathlib import Path
from bit_audit import *

class TestAudit(unittest.TestCase):
    def test_all_permutations(self):
        # Independent encoder uses integer shifts, not the decoder's string indexing.
        cases=0
        for n in range(1,7):
            for m in itertools.permutations(range(n)):
                for x in range(1<<n):
                    q=tuple((x>>i)&1 for i in range(n))
                    c=sum(b<<m[i] for i,b in enumerate(q))
                    s=format(c,f'0{n}b')
                    self.assertEqual(decode(s,m,'msb'),q)
                    self.assertEqual(decode(s[::-1],m,'lsb'),q)
                    cases+=2
                probes=[format(1<<c,f'0{n}b') for c in m]
                self.assertEqual(ideal_probe_map(probes),list(m))
        print(f'Exhaustive decode cases: {cases:,}')
    def test_aggregate(self):
        rng=random.Random(92)
        for n in range(1,13):
            for _ in range(12):
                m=rng.sample(range(n),n); obs=[rng.randrange(1<<n) for _ in range(100)]
                counts={}
                for x in obs:
                    c=sum(((x>>q)&1)<<m[q] for q in range(n))
                    s=format(c,f'0{n}b'); counts[s]=counts.get(s,0)+1
                a=analyze(counts,m)
                self.assertEqual(a['one_counts'],[sum((x>>q)&1 for x in obs) for q in range(n)])
                for i,j in itertools.combinations(range(n),2):
                    self.assertEqual(a['pair_counts'][f'q{i},q{j}'],sum(((x>>i)&1)*((x>>j)&1) for x in obs))
                self.assertEqual(a['weight_counts'],[sum(x.bit_count()==k for x in obs) for k in range(n+1)])
                b=analyze(counts,list(reversed(m)))
                self.assertEqual(a['weight_counts'],b['weight_counts'])
    def test_demo(self):
        counts=parse_counts((Path(__file__).resolve().parents[1]/'data/demo_counts.csv').read_text())
        a=analyze(counts,[0,1,2]); b=analyze(counts,[0,1,2],'lsb')
        self.assertEqual(a['p1'],[.8,.35,.15]); self.assertEqual(b['p1'],[.15,.35,.8]); self.assertEqual(a['p11']['q0,q1'],.3); self.assertEqual(b['p11']['q0,q1'],.05); self.assertEqual(a['weight_counts'],[50,600,350,0]); self.assertEqual(a['weight_counts'],b['weight_counts'])
        self.assertEqual(decode('001',[2,0,1]),(0,1,0))
    def test_invalid(self):
        for body in ['001,1\n01,2','001,1\n001,2','001,-1','001,1.2','001,1e3','0 01,3','1,0','001,9007199254740992','"001",1','001,NaN','001,+1','001,1,2']:
            with self.subTest(body=body),self.assertRaises(ValueError): parse_counts('bitstring,count\n'+body)
        for m in [[0,0,2],[0,1],[0,1,3],[0,True,2]]:
            with self.assertRaises(ValueError): decode('001',m)
        with self.assertRaises(ValueError): ideal_probe_map(['001','001','100'])
        with self.assertRaises(ValueError): ideal_probe_map(['001','011','100'])
        with self.assertRaises(ValueError): decode('001',[0,1,2],'auto')
        with self.assertRaises(ValueError): analyze({'001':-1},[0,1,2])

if __name__=='__main__': unittest.main(verbosity=2)

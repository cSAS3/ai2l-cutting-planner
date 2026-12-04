import itertools, unittest
import numpy as np
from model import theory_sd, draw_units, draw_counts, phase_probabilities

class TestModels(unittest.TestCase):
    def test_exact_joint(self):
        for n,r in itertools.product([2,3,4],[0,.01,.1,1]):
            states=np.array(list(itertools.product([0,1],repeat=n)))
            probs=np.zeros(len(states))
            for p in [.5*(1-np.sqrt(r)),.5*(1+np.sqrt(r))]:
                probs += .5*np.prod(np.where(states,p,1-p),axis=1)
            self.assertAlmostEqual(probs.sum(),1)
            self.assertTrue(np.allclose(probs@states,.5))
            self.assertAlmostEqual(probs@(states[:,0]*states[:,1]),(1+r)/4)
            self.assertAlmostEqual(probs@((states.mean(axis=1)-.5)**2),theory_sd(n,r)**2)
    def test_endpoints(self):
        for n in [1,2,100,10000]:
            self.assertAlmostEqual(theory_sd(n,0),.5/np.sqrt(n))
            self.assertAlmostEqual(theory_sd(n,1),.5)
        a,p=draw_units(np.random.default_rng(42),25,1,500)
        self.assertTrue(np.all(a==a[:,0,None]))
        k,p=draw_counts(np.random.default_rng(42),25,1,500)
        self.assertTrue(np.all((k==0)|(k==25)))
    def test_phase_exact(self):
        t=np.linspace(0,2,201)
        for n in [2,3,100]:
            for offset in [0,.41,2.8]:
                a=phase_probabilities(t,n,True,offset)
                b=phase_probabilities(t,n,False,offset)
                self.assertTrue(np.allclose(a.mean(axis=1),.5+.25*np.cos(2*np.pi*t+offset)))
                self.assertTrue(np.allclose(b.mean(axis=1),.5))
                self.assertTrue(np.all((b>=.25-1e-12)&(b<=.75+1e-12)))
    def test_same_individual_law(self):
        # Shift a uniform phase grid to exactly match a selected staggered unit's law.
        t=np.array([0.,.1,.2,.7]); n=5
        offset=.7; phi=2*np.pi*3/n
        a=phase_probabilities(t,n,True,offset+phi)[:,0]
        b=phase_probabilities(t,n,False,offset)[:,3]
        self.assertTrue(np.allclose(a,b))
if __name__=='__main__': unittest.main(verbosity=2)

"""Independent FP64, single-token reference; catches real cache corruption."""
import numpy as np
import unittest
from cpu_probe import TinyAttention
def reference(model, tokens):
    # Independent scalar-order FP64 dot products; no shared cache implementation.
    e=model.E.astype('float64');p=model.P.astype('float64')
    q,k,v,o,lm=(x.astype('float64') for x in (model.q,model.k,model.v,model.o,model.lm))
    x=e[tokens]+p[:len(tokens)]
    Q=np.array([np.sum(row[:,None]*q,axis=0) for row in x])
    K=np.array([np.sum(row[:,None]*k,axis=0) for row in x])
    V=np.array([np.sum(row[:,None]*v,axis=0) for row in x])
    logits=[]
    for i,row in enumerate(Q):
        z=np.sum(K[:i+1]*row,axis=1)*float(model.scale)
        a=np.exp(z-z.max());a/=a.sum()
        val=np.sum(a[:,None]*V[:i+1],axis=0)
        y=x[i]+np.sum(val[:,None]*o,axis=0)
        logits.append(np.sum(y[:,None]*lm,axis=0))
    return np.array(logits),(K,V)
class TestCacheReference(unittest.TestCase):
    def test_independent_dtype_and_corruption(self):
        m=TinyAttention(); rng=np.random.default_rng(262)
        maxima={'keys':0.,'values':0.,'logits':0.}
        for length in [16,32,64,128]:
            tokens=rng.integers(0,256,length).tolist()
            ref,kvref=reference(m,tokens)
            full,cache=m.forward(tokens)
            for prefix in [1,length//2,length-1]:
                _,prior=m.forward(tokens[:prefix]);tail,actual=m.forward(tokens[prefix:],prior)
                self.assertTrue(np.array_equal(cache[0],actual[0]))
                self.assertTrue(np.array_equal(cache[1],actual[1]))
                # Width-64 sums: conservative gamma_64 * sum(|products|) plus
                # embedding addition. FP32 epsilon=1.19e-7. The chosen
                # absolute key/value band covers near-zero cancellation, while
                # logits take several chained reductions and softmax.
                self.assertTrue(np.allclose(actual[0],kvref[0],rtol=1e-5,atol=2e-6))
                self.assertTrue(np.allclose(actual[1],kvref[1],rtol=1e-5,atol=2e-6))
                self.assertTrue(np.allclose(tail,ref[prefix:],rtol=1e-5,atol=5e-6))
                self.assertEqual(np.argmax(tail,axis=1).tolist(),np.argmax(ref[prefix:],axis=1).tolist())
                for name,err in [('keys',actual[0]-kvref[0]),('values',actual[1]-kvref[1]),
                                 ('logits',tail-ref[prefix:])]:
                    maxima[name]=max(maxima[name],float(np.max(np.abs(err))))
            bad=(cache[0].copy(),cache[1].copy());bad[0][0,0]+=0.25
            self.assertFalse(np.allclose(bad[0],kvref[0],rtol=1e-5,atol=2e-6))
            wrong,_=m.forward([13],bad);correct,_=m.forward([13],cache)
            self.assertFalse(np.allclose(wrong,correct,rtol=1e-5,atol=5e-6))
        print('FP64 reference maximum deviations',maxima,'cache corruption control rejected',flush=True)

"""Optional SDK validation, local StatevectorSampler only. No runtime account/job."""
import qiskit
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit.primitives import StatevectorSampler
from bit_audit import ideal_probe_map, analyze
print('Qiskit',qiskit.__version__)
sampler=StatevectorSampler(seed=42)

def probes(mapping):
    n=len(mapping); circuits=[]
    for q in range(n):
        qc=QuantumCircuit(n,n)
        qc.x(q)
        qc.measure(range(n),mapping)
        circuits.append(qc)
    result=sampler.run(circuits,shots=32).result()
    observed=[]
    for q,pub in enumerate(result):
        counts=pub.data.c.get_counts()
        expected=format(1<<mapping[q],f'0{n}b')
        assert counts=={expected:32},(q,counts,expected)
        observed.append(next(iter(counts)))
        assert analyze(counts,mapping)['one_counts']==[32 if i==q else 0 for i in range(n)]
    assert ideal_probe_map(observed)==mapping
    print('mapping',mapping,'one-hot',observed)
    print(circuits[0].draw())
    print(circuits[0].draw(reverse_bits=True))
    return observed

probes([0,1,2]); probes([2,0,1]); probes([4,1,3,0,2])
# Separate register BitArrays. Do not reconstruct joint probabilities from marginal counts.
q=QuantumRegister(2,'q'); a=ClassicalRegister(1,'a'); b=ClassicalRegister(1,'b')
qc=QuantumCircuit(q,a,b); qc.h(q[0]); qc.cx(q[0],q[1]); qc.measure(q[0],a[0]); qc.measure(q[1],b[0])
pub=sampler.run([qc],shots=256).result()[0]
assert pub.data.a.shape==pub.data.b.shape==()
sa=pub.data.a.get_bitstrings(); sb=pub.data.b.get_bitstrings()
assert len(sa)==len(sb)==256
assert all(x==y for x,y in zip(sa,sb))
print('paired joint outcomes:',{x+y:sum(u+v==x+y for u,v in zip(sa,sb)) for x,y in set(zip(sa,sb))})
print('SDK checks passed (local simulation only).')

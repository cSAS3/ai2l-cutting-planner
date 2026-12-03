"""Qiskit SDK local simulation, never contacts a quantum backend."""
import numpy as np
import qiskit
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, DensityMatrix
from qiskit.primitives import StatevectorSampler

def prepare(phi):
    qc=QuantumCircuit(1)
    qc.h(0)
    qc.p(np.deg2rad(phi),0)
    return qc

def readout(basis):
    qc=QuantumCircuit(1)
    if basis=='Y': qc.sdg(0)
    if basis in ('X','Y'): qc.h(0)
    return qc

# The statevector calculation and finite-shot local sampling are separate.
if __name__=='__main__':
    print('Qiskit', qiskit.__version__, '| LOCAL IDEAL SIMULATION')
    for phi in (0,90,180,270):
        for basis in ('Z','X','Y'):
            qc=prepare(phi).compose(readout(basis))
            p=Statevector.from_instruction(qc).probabilities()[0]
            expected={'Z':.5,'X':(1+np.cos(np.deg2rad(phi)))/2,
                      'Y':(1+np.sin(np.deg2rad(phi)))/2}[basis]
            assert np.isclose(p,expected,atol=1e-12)
            qc.measure_all()
            counts=StatevectorSampler(seed=123).run([qc],shots=1024).result()[0].data.meas.get_counts()
            assert sum(counts.values())==1024
            if np.isclose(expected,0): assert counts.get('0',0)==0
            if np.isclose(expected,1): assert counts.get('0',0)==1024
            print(f'phi={phi:3d} {basis}: P(0)={p:.6f}  counts={counts}')
    # C: a 50:50 mixture of |0> and |1>, not a statevector.
    mixed=DensityMatrix(np.eye(2)/2)
    for basis in ('Z','X','Y'):
        p=mixed.evolve(readout(basis)).probabilities()
        assert np.allclose(p,[.5,.5])
        print(f'C {basis}: exact probabilities={p}')

"""Strict single-register counts audit. No third-party dependencies or network.
Mapping m[q] = classical bit index receiving logical q. 1..12 bits.
Order='msb' means c[n-1]..c[0]; 'lsb' means c[0]..c[n-1].
Not a parser for legacy multi-register strings or raw BitArray bytes.
"""
import argparse, json, re
from pathlib import Path
from itertools import combinations
MAX_TOTAL=2**53-1

def parse_counts(text):
    lines=text.strip().splitlines()
    if not lines or lines[0].strip()!='bitstring,count':
        raise ValueError('Header must be bitstring,count')
    counts={}; n=None; total=0
    for line in lines[1:]:
        if not line.strip(): continue
        parts=line.split(',')
        if len(parts)!=2: raise ValueError('Expected two CSV columns, no quotes')
        s,k=(v.strip() for v in parts)
        if not re.fullmatch(r'[01]{1,12}',s): raise ValueError('Expected 1..12 binary digits; preserve leading zeros')
        if not re.fullmatch(r'[0-9]+',k): raise ValueError('Count must be a nonnegative integer')
        if n is None: n=len(s)
        if len(s)!=n: raise ValueError('Inconsistent width')
        if s in counts: raise ValueError('Duplicate bitstring')
        count=int(k); total+=count
        if total>MAX_TOTAL: raise ValueError('Total exceeds exact integer range (2^53-1)')
        counts[s]=count
    if not counts or total==0: raise ValueError('Positive shot total required')
    return counts

def validate_map(n,m):
    if len(m)!=n or any(type(v) is not int for v in m) or sorted(m)!=list(range(n)):
        raise ValueError('Mapping must be a permutation: m[q] = c index')

def decode(s,m,order='msb'):
    if not re.fullmatch(r'[01]{1,12}',s): raise ValueError('Invalid bitstring')
    n=len(s); validate_map(n,m)
    if order not in ('msb','lsb'): raise ValueError('Invalid order')
    return tuple(int(s[n-1-c if order=='msb' else c]) for c in m)

def analyze(counts,m,order='msb'):
    if not counts: raise ValueError('Empty counts')
    n=len(next(iter(counts))); validate_map(n,m)
    # Revalidate even when a dict is supplied by code rather than CSV.
    if any(type(k) is not int or k<0 or len(s)!=n or not re.fullmatch(r'[01]{1,12}',s) for s,k in counts.items()):
        raise ValueError('Invalid counts')
    total=sum(counts.values())
    if not 0<total<=MAX_TOTAL: raise ValueError('Invalid shot total')
    one=[0]*n; weight=[0]*(n+1); pairs={(i,j):0 for i,j in combinations(range(n),2)}
    for s,k in counts.items():
        bits=decode(s,m,order)
        for i,b in enumerate(bits): one[i]+=k*b
        weight[sum(bits)]+=k
        for i,j in pairs: pairs[i,j]+=k*bits[i]*bits[j]
    return dict(n=n,shots=total,mapping=list(m),order=order,one_counts=one,
        p1=[k/total for k in one],z=[1-2*k/total for k in one],
        pair_counts={f'q{i},q{j}':k for (i,j),k in pairs.items()},
        p11={f'q{i},q{j}':k/total for (i,j),k in pairs.items()},weight_counts=weight)

def ideal_probe_map(probes,order='msb'):
    """Infer mapping from ideal deterministic one-hot calibration only.
    probes[q] is the sole bitstring observed after preparing X(q).
    No noisy hardware inference; reject ambiguous/non-bijective outputs.
    """
    n=len(probes); m=[]
    for s in probes:
        if len(s)!=n or not re.fullmatch(r'[01]{1,12}',s) or s.count('1')!=1:
            raise ValueError('Each probe must be a unique-width one-hot bitstring')
        m.append(n-1-s.index('1') if order=='msb' else s.index('1'))
    validate_map(n,m)
    if order not in ('msb','lsb'): raise ValueError('Invalid order')
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv',type=Path); p.add_argument('--map',required=True,help='comma separated c indices, q0 first')
    p.add_argument('--order',choices=['msb','lsb'],required=True)
    a=p.parse_args()
    try:
        counts=parse_counts(a.csv.read_text(encoding='utf-8-sig'))
        result=analyze(counts,[int(x) for x in a.map.split(',')],a.order)
    except (OSError,ValueError) as e: p.error(str(e))
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()

"""Three address-tagged extended (8,4) check words. Offline use only. No programming pulses."""
from pathlib import Path
from itertools import combinations,product
import argparse
TAGS=(10,12,9)
PERM=(3,0,2,1)
VERSION="D2"
def encode(k,tag):
    if type(k)!=int or k not in range(16):raise ValueError('Code outside 0..15')
    parity=k ^ (15 if bin(k).count('1')%2 else 0)
    checks=sum(((parity>>j)&1)<<i for i,j in enumerate(PERM))
    return k | ((checks^tag)<<4)
def pack(triple):
    if len(triple)!=3:raise ValueError('Need exactly three trim words')
    return bytes(encode(k,t) for k,t in zip(triple,TAGS))
def decode(b):
    if len(b)!=3 or any(encode(k&15,m)!=k for k,m in zip(b,TAGS)):raise ValueError('Check bits or byte order invalid')
    return tuple(k&15 for k in b)
def verify():
    for m in TAGS:
        w=[encode(k,m) for k in range(16)]
        assert len(set(w))==16 and not set([0,255])&set(w)
        assert min(bin(a^b).count('1') for a,b in combinations(w,2))==4
    triples=list(product(range(16),repeat=3))
    imgs={int.from_bytes(pack(t),'big') for t in triples}
    for t in triples:assert decode(pack(t))==t
    assert len(imgs)==4096
    diff={i^next(iter(imgs)) for i in imgs}
    assert sum(bin(d).count('1')<4 for d in diff)==1
    miss={k:sum(bin(d).count('1')==k for d in diff) for k in range(1,6)}
    print('All 4096 valid images decode. Undetected bit masks by weight',miss)
    for i,j in combinations([0,1,2],2):
        for a in triples:
            b=bytearray(pack(a));b[i],b[j]=b[j],b[i]
            assert int.from_bytes(b,'big') not in imgs
if __name__=='__main__':verify()


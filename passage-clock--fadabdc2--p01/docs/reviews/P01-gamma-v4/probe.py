from fractions import Fraction as F
from unittest.mock import patch
from random import Random
from pathlib import Path
from math import lcm
import json,csv
from passage import simulate,plain_thresholds,study

# Give the real MT19937 and standard-library randrange a reproducible state
# with prescribed first 32-bit outputs, for rare-ticket support checks.
def undo_left(value,k,mask):
    word=value
    for _ in range(32):
        word=value^((word << k)&mask)
    return word
def undo_right(value,k):
    word=value
    for _ in range(32):
        word=value^(word>>k)
    return word
def untemper(y):
    return undo_right(undo_left(undo_left(undo_right(y,18),15,0xefc60000),7,0x9d2c5680),11)
def programmed_rng(den,tickets):
    words=[]
    for ticket in tickets:
        assert 32 < den.bit_length() < 64 and 0<=ticket<2**den.bit_length()
        words.extend([ticket & ((1<<32)-1),(ticket>>32)<<(64-den.bit_length())])
    r=Random(0)
    r.setstate((3,tuple([untemper(w) for w in words]+[0]*(624-len(words))+[0]),None))
    return r
N=10**17
cases=[
    ('rare up: reject out-of-range first',F(N-1,N),F(1,N),[N,N-1],1,1),
    ('rare up: neighboring losing ticket',F(N-1,N),F(1,N),[N-2],0,1),
    ('rare down and true zero-ticket exit',F(1,N),F(N-1,N),[0],0,1),
    ('rare down and adjacent upper exit',F(1,N),F(N-1,N),[1],1,1),
    ('rare hold and upper exit on next draw',F(2,5),F(3,5)-F(1,N),[N-1,N-2],1,2),
    ('positive internal right smaller than grid',F(1,4),F(1,2**54),[2**52],1,1),
]
for label,down,up,tickets,hit,steps in cases:
    den=lcm(down.denominator,up.denominator)
    r=programmed_rng(den,tickets)
    with patch('passage.Random',return_value=r):
        observed=simulate([down],[up],1,1,33)
    assert (observed['hits'],observed['steps'])==(hit,steps),(label,observed)
    print(label,observed['hits'],observed['steps'])
grid=F(1,2**53)
checked=0
for den in (2**54,3*2**54,10**17,2**80,2**513+1):
    for tiny in (1,2,3,7):
        for mid in (1,den//7,den//3,den//2,den-2*tiny):
            for a,b in [(mid,tiny),(tiny,mid),(mid,den-mid-tiny)]:
                if a+b>den:continue
                d,u=F(a,den),F(b,den); m=1-d-u
                if not any(0<p<grid for p in (d,u,m)):continue
                D,left,right=plain_thresholds(d,u)
                assert D and (F(left,D),F(right-left,D),F(D-right,D))==(d,u,m)
                checked+=1
print('independent exact ticket masses for affected rows',checked)

from tempfile import TemporaryDirectory
with TemporaryDirectory() as output:
    for up, expected in [
        ('1/100000000000000000', 299573227355399098),
        ('19/20', 1),
        ('949999999999999999/1000000000000000000', 2),
    ]:
        cfg = dict(seed=11, batches=1, paths_per_batch=1,
                   cases=[dict(name='boundary', width=2, start=1, up=up)])
        answer = study(cfg, Path(output))[0]
        assert answer['n95'] == expected
        print('width-2 user input', up, answer['n95'])

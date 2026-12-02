"""Measure identical work under several packet sizes, arrival orders and flush strategies."""
import csv
import sys
from statistics import median
from time import perf_counter_ns
from unittest.mock import patch
from folio import Op, Replica

def trial(packets,combined):
    peer=Replica('shapes','reader')
    if combined:
        peer.receive_many(packets)
    else:
        for packet in packets:
            peer.receive(packet)
    return peer

def measure(n,size,reverse,combined):
    origin=Replica('shapes','writer')
    origin.insert(0,'字'*n)
    full=origin.export()
    packets=[dict(full,ops=full['ops'][i:i+size]) for i in range(0,n,size)]
    if reverse:
        packets.reverse()
    elapsed=[]
    for _ in range(3):
        start=perf_counter_ns()
        peer=trial(packets,combined)
        elapsed.append((perf_counter_ns()-start)/1e6)
        assert peer.export()==full and peer.receipt()==origin.receipt()
    # Count integration work outside the timer, including any rebuilt DAG.
    calls=0
    lookups=0
    needs=Op.needs
    integrate=Replica._integrate
    def traced(self,op):
        nonlocal calls
        calls+=1
        integrate(self,op)
    def counted(self):
        nonlocal lookups
        lookups+=1
        return needs(self)
    with patch.object(Replica,'_integrate',traced), patch.object(Op,'needs',counted):
        assert trial(packets,combined).text==origin.text
    return [n,size,len(packets),'reversed' if reverse else 'forward',
            'together' if combined else 'separate',calls,lookups,f'{median(elapsed):.3f}']

if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['operations','packet_size','packet_count','order','transaction','integrations','dependency_set_reads','median_ms'])
    for n in (128,512):
        for size in (1,8,n):
            for reverse in (False,True):
                for combined in (False,True):
                    out.writerow(measure(n,size,reverse,combined))

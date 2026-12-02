"""Check the normal coach entry against a separately transcribed physical rule oracle."""
from collections import Counter

from game import diagnose
from roster import BILLS
from reviews.acceptance_check import trees

def check_bill(bill):
    schedules=[(path,solo==bill.solo,not bill.duet or bill.duet in path)
               for solo,_,path in trees(bill.order)]
    wins=[path for path,solo,met in schedules if solo and met]
    # Test every opening and every prefix of the lexicographically first winning
    # and losing histories, including first-failure diagnosis past the failure.
    probes={(path[0],) for path,_,_ in schedules} | {()}
    first_loss=next(path for path,solo,met in schedules if not (solo and met))
    for sample in (min(wins),first_loss):
        probes.update(sample[:i] for i in range(1,len(sample)+1))
    for played in probes:
        pivot=next((j for j in range(1,len(played)+1)
                    if not any(w[:j]==played[:j] for w in wins)),None)
        prefix=played[:pivot-1] if pivot else played
        info=diagnose(bill, list(played))
        assert info['failed_turn']==pivot and tuple(info['prefix'])==prefix
        expected={}
        for path,solo,met in schedules:
            if path[:len(prefix)]!=prefix or len(prefix)==len(path):
                continue
            counts=expected.setdefault(path[len(prefix)],Counter())
            counts.update(total=1,solo=int(solo),duet=int(met),wins=int(solo and met))
        assert info['options']==expected, (bill,played)
    return len(probes)

if __name__=='__main__':
    total=0
    for bid,b in BILLS.items():
        probes=check_bill(b)
        total+=probes
        print(bid,'prefixes:',probes)
    print(f'{total} replay positions; all irreversible turns, pivot prefixes, and four counters for every next action matched the independent card transcription.')

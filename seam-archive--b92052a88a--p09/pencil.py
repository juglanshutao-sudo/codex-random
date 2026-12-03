"""Persistent paper marks and extraction receipts, indexed by sediment strip."""
from dataclasses import dataclass
from game import NAMES, WELLS

@dataclass
class Mark:
    row: int
    well: str
    rock: str
    collected: str = ""

@dataclass
class Receipt:
    number: str
    turn: int
    player: int
    well: str
    marks: list
    contacts: list
    regular: bool

    @property
    def amount(self):
        return 1 + sum(contact[-1] for contact in self.contacts)

def trace(survey, moves):
    marks = [Mark(0,well,letter) for well,letter in zip(WELLS,survey.bases)]
    receipts = []
    strip = 0
    counts = [0,0]
    for i,move in enumerate(moves):
        player=i%2
        if move=="pass":
            continue
        action,well=move.split()
        if action=="core":
            core=[m for m in marks if m.well==well and not m.collected]
            counts[player]+=1
            number=NAMES[player][0]+str(counts[player])
            contacts=[]
            for lower,upper in zip(core,core[1:]):
                pair=lower.rock+upper.rock
                contacts.append((lower.row,upper.row,pair,survey.tariffs(player).get(pair,0)))
            receipts.append(Receipt(number,i+1,player,well,core,contacts,strip < 8))
            for mark in core:
                mark.collected=number
        else:
            pair=survey.cards[strip]
            if action=="flip":
                pair=pair[::-1]
            strip+=1
            neighbour=WELLS[WELLS.index(well)+1]
            marks.extend((Mark(strip,well,pair[0]),Mark(strip,neighbour,pair[1])))
    return marks,receipts

def ledger(survey,moves):
    _,receipts=trace(survey,moves)
    lines=[f"FIELD {survey.seed}  /  RECEIPTS AFTER {len(moves)} TURNS",
           "Read each pair from its lower strip row to its upper. Row 0 is the base."]
    totals=[0,0]
    for r in receipts:
        core="".join(m.rock for m in r.marks)
        lines.append(f"{r.number}  Turn {r.turn:2}  {NAMES[r.player]:5}  Well {r.well}  {core}  |  specimen +1")
        for a,b,pair,value in r.contacts:
            lines.append(f"    rows {a} → {b}    {pair}  +{value}")
        totals[r.player]+=r.amount
        lines.append(f"    specimen total {r.amount}; running {NAMES[r.player]} total {totals[r.player]}")
    lines.append(f"Archive totals   Amber {totals[0]}   Blue {totals[1]}")
    return "\n".join(lines)

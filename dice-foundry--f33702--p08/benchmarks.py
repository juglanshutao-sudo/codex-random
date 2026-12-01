"""Read the three published face tables, check expectations, print exact counts."""
from foundry import match
from fractions import Fraction

CASES = [
    ("Schaefer-Schweig ex. 2.3",{"A":[9,5,1],"B":[8,4,3],"C":[7,6,2]},
     {"AB":"5/9","BC":"5/9","CA":"5/9"}),
    ("NRICH Dicey Dice",{"A":[5,5,4,4,1,1],"B":[4,4,3,3,3,2],"C":[6,6,2,2,2,2]},
     {"AB":"5/9","BC":"5/9","CA":"5/9"}),
    ("Grime, Curious dice",{"A":[4,4,4,4,4,9],"B":[3,3,3,3,8,8],"C":[2,2,2,7,7,7],
                             "D":[1,1,6,6,6,6],"E":[0,5,5,5,5,5]},
     {"AB":"13/18","BC":"2/3","CD":"2/3","DE":"13/18","EA":"25/36",
      "AC":"7/12","CE":"7/12","EB":"5/9","BD":"5/9","DA":"5/9"})]


def run():
    for title,dice,edges in CASES:
        print(title)
        for (a,b),expected in edges.items():
            w,t,l = match(dice[a],dice[b])
            p = Fraction(w,w+t+l)
            if p != Fraction(expected):
                raise AssertionError((title,a,b,p,expected))
            print(f"  {a} > {b}: {w} wins, {t} ties, {l} losses; raw P = {p}")
    print("16 directed reference edges checked.")

if __name__=="__main__":
    run()

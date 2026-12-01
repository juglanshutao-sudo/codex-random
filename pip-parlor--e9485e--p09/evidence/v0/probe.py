"""Bounded two-ply decision experiment. Values are score difference after best reply."""
from collections import Counter
from itertools import product
from statistics import mean
def value(board):
    return sum(sum(face*n*n for face,n in Counter(lane).items()) for lane in board)
def place(own, opp, face, lane):
    a=[list(col) for col in own]; b=[list(col) for col in opp]
    a[lane].append(face)
    b[lane]=[v for v in b[lane] if v!=face]
    return a,b
def solve(player,opponent,face):
    for col in range(3):
        a,b=place(player,opponent,face,col)
        replies=[]
        for other in range(1,7):
            choices=[]
            for c in range(3):
                if len(b[c])<3:
                    b1,a1=place(b,a,other,c)
                    choices.append(value(a1)-value(b1))
            replies.append(min(choices))
        print(f'{chr(65+col)} immediate={value(a)-value(b):+} worst_replies={replies} mean={mean(replies):.3f}')
if __name__=='__main__':
    solve([[4,4],[2,5],[1,2]],[[1,5],[4,4],[3,6,3]],4)

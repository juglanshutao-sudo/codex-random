"""等边数不同可达状态数的实测；状态计数与理论边界均断言。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import graph
from game import Board, Solver

def count(label,pairs,colors,cap,want):
    board=Board(graph(pairs,colors))
    solver=Solver(board,cap)
    try:
        v=str(solver.value(board.initial))
    except ValueError as e:
        if '状态限额' not in str(e):
            raise
        v='限额中止'
    result=(v,len(solver.values))
    assert result==want,(label,result,want)
    print(label,'输入边',len(pairs),'限额',cap,'实际存储局面',result[1],'结论',v)

n=18
count('18 条蓝边串联',[(i,i+1) for i in range(n)],'B'*n,32768,('18',19))
count('18 条蓝边各自接地',[(0,i+1) for i in range(n)],'B'*n,32768,('限额中止',32768))
count('12 条蓝边各自接地',[(0,i+1) for i in range(12)],'B'*12,32768,('12',4096))

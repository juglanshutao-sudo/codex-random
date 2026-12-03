"""Re-run the independent review's four paper cases. Optionally render full PDFs."""
import argparse
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from board import Board, replay
from counters import load
from paper import export


def texts(path):
    tree = ET.parse(path)
    return [node.text for node in tree.iter('{http://www.w3.org/2000/svg}text')]


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('directory', type=Path)
    cli.add_argument('--pdf', action='store_true')
    args = cli.parse_args()
    for a,n,count,weight,val in ((3,2,2,4,9),(7,3,3,16,49)):
        b = Board(a,a,n)
        b.finish()
        out = args.directory/f'overflow-{count}'
        export(b,out,args.pdf)
        instr = texts(out/'board.svg')
        assert f'最高格有 {count} 枚，每枚值 {weight}。保留全部筹码。' in instr
        equation = f'按枚计值：{count} × {weight} + 其余格 1 = {val}。'
        assert equation in instr
        print(out.name,equation)
    for seed,contains,expected in ((1,True,5),(3,False,3)):
        board = replay(load(root/'examples/seven/exchange.json'))
        board.finish(seed=seed)
        out = args.directory/f'seed-{seed}'
        export(board,out,args.pdf)
        paper = texts(out/'origins-1.svg')
        idx = paper.index('32')
        id_,leaves = paper[idx-1],paper[idx+1].split()
        assert board.live[id_] == board.rim(5)
        assert ('o0.1' in leaves) is contains and len(leaves)==expected
        print(out.name, 'weight=32', id_, leaves, 'o0.1?', contains)


if __name__ == '__main__':
    main()

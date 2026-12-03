"""Compare, inject and audit local text anchors from the command line."""
import argparse
import json
from pathlib import Path
import sys

from fingerprint import METHODS, span_evidence, index, match, tokenize


def describe(idx):
    return dict(tokens=idx.tokens, selection_hashes=[hex(h) for h in idx.hashes],
                join_hashes=[hex(h) for h in idx.join_hashes],
                window_winners=idx.windows, selected_positions=idx.selected)


def read_words(path):
    return tokenize(Path(path).read_text(encoding="utf-8"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("left")
    p.add_argument("right")
    p.add_argument("--k", type=int, default=3)
    p.add_argument("--w", type=int, default=5)
    p.add_argument("--bits", "--select-bits", type=int, default=64, help="selection width; also the default join width")
    p.add_argument("--join-bits", type=int, help="number of digest bits used for the candidate join")
    p.add_argument("--method", choices=METHODS, default="winnow")
    p.add_argument("--passage", help="insert the same normalized passage in both texts")
    p.add_argument("--at", type=int, nargs=2, metavar=("LEFT","RIGHT"))
    p.add_argument("--take", type=int, help="insert only this many passage tokens")
    p.add_argument("--json", type=Path, help="save full token/window/position ledger to a new file")
    args=p.parse_args()
    try:
        left, right=read_words(args.left),read_words(args.right)
        if args.passage is None and (args.at is not None or args.take is not None):
            raise ValueError("--at and --take require --passage")
        if args.passage:
            words=read_words(args.passage)
            length=len(words) if args.take is None else args.take
            i,j=args.at if args.at is not None else (len(left),len(right))
            if not 0<=length<=len(words) or not 0<=i<=len(left) or not 0<=j<=len(right):
                raise ValueError("insertion position or passage length outside token range")
            left=left[:i]+words[:length]+left[i:]
            right=right[:j]+words[:length]+right[j:]
        a=index(left,args.k,args.w,args.bits,args.method,join_bits=args.join_bits)
        b=index(right,args.k,args.w,args.bits,args.method,join_bits=args.join_bits)
        summary=dict(method=args.method,k=args.k,w=args.w,selection_bits=args.bits,
                     join_bits=args.bits if args.join_bits is None else args.join_bits,
                     tokens=[len(left),len(right)],anchors=[len(a.selected),len(b.selected)],
                     **match(a,b,counters=True))
        if args.passage:
            summary["injection"]=dict(start_left=i,start_right=j,length=length,
                **span_evidence(a,b,i,j,length,args.k),
                classic_theorem_applies=args.method=="winnow" and length>=args.k+args.w-1)
        if args.json:
            report=dict(format="text-anchor-ledger-v3",summary=summary,left=describe(a),right=describe(b))
            with args.json.open("x",encoding="utf-8") as f:
                json.dump(report,f,ensure_ascii=False,indent=2)
                f.write("\n")
        print(json.dumps(summary,ensure_ascii=False,indent=2))
    except (ValueError,OSError) as err:
        p.exit(2,f"ledger: {err}\n")


if __name__=="__main__":
    main()

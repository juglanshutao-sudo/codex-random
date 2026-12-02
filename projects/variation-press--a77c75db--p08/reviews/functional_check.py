"""Run from anywhere with the candidate project directory as argv[1]."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(project/"vendor"/"chess-1.11.2.zip"))
import chess.pgn

def app(*args):
    return subprocess.run([sys.executable,"-B",str(project/"variation_press.py"),*map(str,args)],
                          capture_output=True,text=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1"))

def fen(node):
    return node.board().fen(en_passant="fen")

with tempfile.TemporaryDirectory() as work:
    w = Path(work)
    source = project/"examples"/"lesson.pgn"
    book = w/"book"
    a,b,c = app("build",source,book),app("verify",source,book),app("trace",source,book,"g001-v003")
    assert [a.returncode,b.returncode,c.returncode] == [0,0,0]
    print(a.stdout.strip(),b.stdout.strip(),c.stdout.splitlines()[:2])
    idx = json.loads((book/"index.json").read_bytes())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == idx["source_sha256"]
    lines = source.read_text().splitlines()
    with source.open() as handle:
        games = list(iter(lambda:chess.pgn.read_game(handle),None))
    assert len(games) == 3 and len(idx["cards"]) == 9
    for card in idx["cards"]:
        origin = games[card["game"]-1]
        for step in card["child_path"]:
            origin = origin.variations[step]
        assert lines[card["source_line"]-1][card["source_column"]-1:].startswith(origin.san())
        with (book/card["question"]).open() as q, (book/card["answer"]).open() as a:
            question,answer = chess.pgn.read_game(q),chess.pgn.read_game(a)
        assert not question.errors and not answer.errors and not list(question.mainline_moves())
        assert fen(question) == fen(answer) == fen(origin.parent) == card["start_fen"]
        origline = [origin,*origin.mainline()]
        recorded = list(answer.mainline())
        assert [x.move for x in recorded] == [x.move for x in origline]
        assert [x.nags for x in recorded] == [x.nags for x in origline]
        assert [x.comment for x in recorded] == [x.comment for x in origline]
        assert fen(answer.end()) == fen(origline[-1]) == card["end_fen"]
    black = next(row for row in idx["cards"] if row["id"] == "g003-v002")
    assert (black["line_san"],black["end_fen"]) == (["b1=N"],"7K/8/8/8/8/8/8/1n4k1 w - - 0 42")
    print("replayed source/questions/answers for 9 paths; hand-checked underpromotion",black["end_fen"])
    aq = book/"questions"/"g001-v001.pgn"
    good = aq.read_bytes()
    aq.write_bytes(good+b"\n")
    badv = app("verify",source,book)
    seen = app("build",source,book)
    assert badv.returncode == seen.returncode == 2 and aq.read_bytes() == good+b"\n"
    aq.write_bytes(good)
    assert app("verify",source,book).returncode == 0
    print("edited/occupied/recovered",badv.returncode,seen.returncode,0)
    partial = w/"partial.pgn"
    partial.write_text("1.e4 e5 *\n\n1.e4 (1.e9) *\n")
    fail = app("build",partial,w/"partial")
    assert fail.returncode == 2 and not (w/"partial").exists()
    print("later game fails atomically",fail.stderr.strip())
    compact = w/"compact.pgn"
    compact.write_text("1.e4 e5*\n")
    upstream = chess.pgn.read_game(io.StringIO(compact.read_text()))
    assert not upstream.errors and len(list(upstream.mainline_moves())) == 2
    rb = app("build",compact,w/"compact")
    print("compact self-terminating asterisk",rb.returncode,(rb.stdout+rb.stderr).strip())
    assert rb.returncode == 0 and app("verify",compact,w/"compact").returncode == 0, "asterisk tokenizer"
    spaced = w/"spaced.pgn"
    spaced.write_text("1.e4 e5 *\n")
    assert app("build",spaced,w/"spaced").returncode == 0
    for folder in ["questions","answers"]:
        suffix = Path(folder)/"g001-v001.pgn"
        assert (w/"spaced"/suffix).read_bytes() == (w/"compact"/suffix).read_bytes()
    print("compact/space separated PGN: question and answer bytes match")

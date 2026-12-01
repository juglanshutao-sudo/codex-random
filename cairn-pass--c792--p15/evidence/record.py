"""Record the real console over a PTY and produce a reproducible full game."""
import errno
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import sys
import termios
import fcntl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from journal import Journal
from kalah import END, choose, legal
from test_cairn import reference


def session(name, columns, arguments, commands):
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, columns, 0, 0))
    with subprocess.Popen([sys.executable, "-B", "play.py", *arguments],
                          stdin=slave, stdout=slave, stderr=slave, cwd=ROOT) as child:
        os.close(slave)
        transcript = bytearray()
        for command in commands + [None]:
            chunk = bytearray()
            while command is None or not chunk.endswith(b" > "):
                if not select.select([master], [], [], 8)[0]:
                    raise TimeoutError("Console did not reach its prompt.")
                try:
                    segment = os.read(master, 16384)
                except OSError as ex:
                    if ex.errno != errno.EIO:
                        raise
                    break
                if not segment:
                    break
                chunk.extend(segment)
            transcript.extend(chunk)
            if command:
                os.write(master, command.encode() + b"\n")
        os.close(master)
        assert child.wait() == 0
    (HERE / name).write_bytes(bytes(transcript).replace(b"\r\n", b"\n"))


def main():
    session("wide-terminal.txt", 80, ["--seat", "south", "--level", "guide"],
            ["preview 3", "3", "1", "undo", "redo", "history", "quit"])
    session("linear-terminal.txt", 40, ["--start", "short", "--seat", "both", "--first", "north", "--linear"],
            ["4", "hint", "undo", "redo", "quit"])
    session("endgame-terminal.txt", 80, ["--load", "evidence/endgame.json"],
            ["study", "preview 5", "5", "undo", "quit"])
    game = Journal("classic", "south", "both", "guide")
    visited = [0, 0]
    while game.current.side != END:
        state = game.current
        depth = 8 if state.side == 0 else 5
        analysis = choose(state, depth)
        assert analysis.pit in legal(state)
        oracle, captured = reference(state, analysis.pit)
        event = game.play(analysis.pit)
        assert (event.after, event.captured) == (oracle, captured)
        visited[state.side] += analysis.visited
    path = HERE / "match.json"
    game.save(path, replace_game=path.exists())
    replay = subprocess.check_output([sys.executable,"-B","play.py","--replay",str(path)],
                                     text=True, cwd=ROOT)
    (HERE/"match.txt").write_text(replay)
    tactics = sum(e.captured > 0 for e in game.events)
    boni = sum(e.after.side == start.side for e, start in zip(game.events, game.positions))
    print(f"Classic Expert South vs Guide North: {game.cursor} moves, {tactics} captures, {boni} bonus sows.")
    print(f"Visited South {visited[0]}, North {visited[1]}. Final {game.current.board[6]}-{game.current.board[13]}.")
    print("Each move independently matched a quotient/remainder sow. Three live PTYs recorded.")


if __name__ == "__main__":
    main()

"""Exercise the CLI over identical bytes delivered by file and stdin."""
import codecs
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASE = b'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 '
cases = [
    ('bad-tag-byte', b'[White "D\xff"]\n1. e4 *', 2, None),
    ('bad-comment-byte', b'1. e4 {X\xff} *', 2, None),
    ('utf8-bom', codecs.BOM_UTF8 + '[White "棋手"]\n1. e4 *'.encode(), 0, 0),
    ('fen-round-zero', b'[FEN "' + BASE + b'0"]\n*', 2, None),
    ('fen-round-one', b'[FEN "' + BASE + b'1"]\n*', 0, 0),
    ('fen-round-34', (ROOT / "examples/lindores-window.pgn").read_bytes(), 0, 66),
]
failures = 0
with TemporaryDirectory(dir=ROOT) as temp:
    for name, blob, expected_rc, first_ply in cases:
        for entry in ['file', 'stdin']:
            file = Path(temp) / "input.pgn"
            file.write_bytes(blob)
            path = str(file) if entry == 'file' else '-'
            result = subprocess.run([sys.executable, '-B', str(ROOT / 'witness.py'), path, '--json'],
                                    input=blob if entry == 'stdin' else None, capture_output=True)
            try:
                doc = json.loads(result.stdout.decode('utf-8')) if result.stdout else {}
                observed = doc.get('history', {}).get('first_game_ply')
                valid_utf8 = True
            except (UnicodeDecodeError, ValueError):
                observed = None
                valid_utf8 = False
            ok = (result.returncode == expected_rc and valid_utf8 and
                  (observed == first_ply if expected_rc == 0 else not result.stdout))
            failures += not ok
            print(json.dumps(dict(case=name, entry=entry, expected_rc=expected_rc,
                                  actual_rc=result.returncode, stdout_bytes=len(result.stdout),
                                  utf8_json_or_empty=valid_utf8, first_game_ply=observed,
                                  stderr=result.stderr.decode('utf-8',errors='replace').strip(), passed=ok),
                             ensure_ascii=False))
print(json.dumps({"checks":2*len(cases), "failures":failures}))
sys.exit(bool(failures))

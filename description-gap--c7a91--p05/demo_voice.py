"""Recreate synthetic voice durations and a timed description-only audio preview."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

from formats import load_script, parse_vtt
from run import compile_plan

BASE = Path(__file__).resolve().parent
# Order = screenplay order, windows = frame authoring decisions in milliseconds.
CANDIDATES = [
    ('s01', 'The paper map lies flat on the table.', 3000, 9000, 1),
    ('s02', 'Two lanes meet at a red dot.', 3000, 9000, 8),
    ('s03', 'A finger traces the left lane.', 3000, 9000, 7),
    ('s04', 'The cyclist passes a stone bridge.', 9200, 12000, 4),
    ('s05', 'The map turns sideways.', 14000, 17000, 5),
    ('s06', 'Three dotted bends lead toward a small square marked with a dark flag.', 16300, 19000, 4),
    ('s07', 'A blue arrow points north.', 18000, 22000, 8),
    ('s08', 'The last bend follows the river.', 26000, 30000, 7),
    ('s09', 'The finger stops at the flag.', 29500, 33000, 8),
]


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    lines, measured, audio = [], [], {}
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / 'sentence.txt'
        for ident, text, start, end, weight in CANDIDATES:
            source.write_text(text, encoding='utf-8')
            command = ['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                       'flite=textfile=sentence.txt:voice=slt', '-ar', '16000', '-ac', '1',
                       '-c:a', 'pcm_s16le', '-f', 'wav', '-']
            payload = subprocess.run(command, cwd=tmp, check=True, capture_output=True).stdout
            with wave.open(BytesIO(payload)) as wav:
                pcm = wav.readframes(16000 * 60)
                assert wav.getsampwidth() == 2 and wav.getframerate() == 16000
            audio[ident] = pcm
            frames = len(pcm) // 2
            duration = (frames * 1000 + 15999) // 16000
            measured.append({'id': ident, 'pcm_frames': frames, 'sample_rate_hz': 16000, 'duration_ms': duration})
            lines.append(dict(id=ident, text=text, start_ms=start, end_ms=end, duration_ms=duration, weight=weight))
    script = json.dumps({'duration_ms': 35000, 'lines': lines}, ensure_ascii=False, indent=2) + '\n'
    (out / 'map.json').write_text(script, encoding='utf-8')
    (out / 'voice-measurements.json').write_text(json.dumps(measured, indent=2) + '\n', encoding='utf-8')
    duration, lines = load_script(script)
    cues = []
    for i, name in enumerate(['dialogue.vtt', 'sound.vtt'], 1):
        cues.extend(parse_vtt((BASE / 'demo' / name).read_text(), f'{i}:{name}', duration))
    plan = compile_plan(duration, lines, cues)
    mix = bytearray(2 * 16 * duration)
    for take in plan['selected']:
        start = 2 * 16 * take['start_ms']
        pcm = audio[take['id']]
        mix[start:start + len(pcm)] = pcm
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', '16000', '-ac', '1',
                    '-i', '-', '-c:a', 'libmp3lame', '-b:a', '32k', str(out / 'map-description.mp3')],
                   input=bytes(mix), check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, help='new directory for demo files')
    args = parser.parse_args()
    try:
        run(args.out)
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        sys.exit(f'Voice generation failed: {e}')

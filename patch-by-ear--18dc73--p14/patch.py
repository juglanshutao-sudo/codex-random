"""Run an inverse sound match or audition a saved, edited preset."""
import argparse
import json
from pathlib import Path
import sys
import wave
import numpy as np
from instrument import KEYS, LOW, HIGH, NOTES, dump, read_wav, render, write_wav
from matcher import infer

ROOT = Path(__file__).resolve().parent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='action', required=True)
    match = sub.add_parser('match', help='Estimate controls from one 0.8 s WAV.')
    match.add_argument('input', type=Path)
    match.add_argument('out', type=Path, help='New output directory.')
    synth = sub.add_parser('render', help='Render an edited preset JSON to WAV.')
    synth.add_argument('preset', type=Path)
    synth.add_argument('wav', type=Path)
    args = cli.parse_args()
    if args.action == 'match':
        x = read_wav(args.input)
        with np.load(ROOT / 'model.npz', allow_pickle=False) as model:
            report, y = infer(model, x)
        args.out.mkdir(parents=True, exist_ok=False)
        dump(args.out / 'report.json', report)
        if y is not None:
            dump(args.out / 'preset.json', report['preset'])
            write_wav(args.out / 'reconstruction.wav', y)
        print(json.dumps(report, indent=2))
        return 0 if y is not None else 3
    preset = json.loads(args.preset.read_text())
    p = np.array([float(preset[k]) for k in KEYS])
    note, peak, phase = preset['midi'], float(preset['peak']), float(preset['phase_rad'])
    if (preset['voice'] != 'saw12-lp4-ar-v1' or not np.all((LOW <= p) & (p <= HIGH))
            or note not in NOTES or not 0 < peak <= 1 or not np.isfinite(phase)):
        raise ValueError('Preset voice or control value is outside the documented range.')
    if args.wav.exists():
        raise FileExistsError('Output WAV already exists.')
    write_wav(args.wav, render(p, note, peak, phase))
    print(args.wav)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, TypeError, KeyError, EOFError, OSError, wave.Error) as err:
        sys.exit(f'Input/output error: {err}')

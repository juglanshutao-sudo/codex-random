"""PGM to single-IDAT grayscale PNG. Run with --help for available strategies."""
import argparse
import json
import re
from pathlib import Path

from rowwitness import NAMES, Trial


def read_pgm(path):
    data = path.read_bytes()
    # Consume exactly one delimiter after maxval to retain binary whitespace pixels.
    gap = rb"(?:[ \t\r\n\v\f]|\#[^\r\n]*)+"
    match = re.match(b"P5" + gap + rb"(\d+)" + gap + rb"(\d+)" +
                     gap + rb"0*255(?:\#[^\r\n]*)?([ \t\r\n\v\f])", data)
    if not match:
        raise ValueError("expected binary P5 PGM with maxval 255")
    width, height = map(int, match.group(1, 2))
    pixels = data[match.end():]
    if match.group(3) == b"\r" and pixels.startswith(b"\n") and len(pixels) == width*height+1:
        pixels = pixels[1:]
    if width < 1 or height < 1 or len(pixels) != width * height:
        raise ValueError("invalid dimensions or raster length")
    return [pixels[i:i+width] for i in range(0, len(pixels), width)]


def main():
    parser = argparse.ArgumentParser(description="将 8 位 P5 PGM 编码为灰度 PNG。")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--strategy", choices=(*NAMES, "heuristic", "search", "exact"), default="search")
    parser.add_argument("--budget", type=int, default=60)
    args = parser.parse_args()
    try:
        trial = Trial(read_pgm(args.input))
        certificate = {}
        if args.strategy == "exact":
            combinations = 5 ** min(6, trial.height)
            if trial.height > 5 or combinations * trial.width * trial.height > 20_000_000:
                raise ValueError("精确模式限五行且总枚举像素不超过两千万")
            modes, optimal_bytes, ties = trial.exhaustive()
            probes = combinations
            certificate = dict(optimal_idat=optimal_bytes, optimal_assignments=ties,
                               assignments_checked=combinations)
        elif args.strategy == "search":
            _, _, _, modes, _, trace = trial.search(args.budget)
            probes = len(trace)
        elif args.strategy == "heuristic":
            modes, probes = trial.heuristic(), 0
        else:
            modes, probes = (NAMES.index(args.strategy),)*trial.height, 0
        image = trial.file(modes)
        args.output.write_bytes(image)
        print(json.dumps({"width": trial.width, "height": trial.height, "png_bytes": len(image),
                          "modes": list(modes), "extra_probes": probes if args.strategy != "exact" else 0,
                          **certificate}))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"编码失败：{exc}\n")


if __name__ == "__main__":
    main()

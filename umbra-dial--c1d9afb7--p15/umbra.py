#!/usr/bin/env python3
"""Build a printable dial and matched paper gnomon."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from dial import PAGES, Spec, face, pattern
from drawing import save_pdf
from observe import Session, field_sheet, save_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latitude", type=float, required=True, help="signed degrees; south is negative")
    parser.add_argument("--radius", type=float, default=80, help="outer dial radius in mm (default 80)")
    parser.add_argument("--style", type=float, default=58, help="sloping gnomon edge in mm (default 58)")
    parser.add_argument("--paper", choices=PAGES, default="a4", help="paper size (default a4)")
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    parser.add_argument("--svg-only", action="store_true", help="omit PDF; no third-party dependencies")
    parser.add_argument("--date", help="field log local civil date, YYYY-MM-DD")
    parser.add_argument("--longitude", type=float, help="field log signed degrees, east positive")
    parser.add_argument("--utc-offset", help="effective clock offset on that date, e.g. --utc-offset=-04:00")
    args = parser.parse_args()
    spec = Spec(args.latitude,args.radius,args.style,args.paper)
    try:
        spec.validate()
        observation = Session.from_args(args.date, spec.latitude, args.longitude, args.utc_offset)
        if args.out.exists():
            raise ValueError(f"destination already exists: {args.out}; choose a new directory")
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=args.out.parent, prefix=".umbra-") as tmp:
            staged = Path(tmp)/"sheets"
            staged.mkdir()
            dial,fin = face(spec),pattern(spec)
            dial.svg(staged/"01-dial.svg")
            fin.svg(staged/"02-gnomon.svg")
            if observation:
                log = field_sheet(spec,observation)
                log.svg(staged/"observation.svg")
                save_csv(observation,staged/"observation.csv")
            if not args.svg_only:
                try:
                    save_pdf([dial,fin],staged/"field-plates.pdf")
                    if observation:
                        save_pdf([log],staged/"observation.pdf")
                except ModuleNotFoundError as error:
                    if error.name == "reportlab":
                        raise ValueError("PDF needs reportlab (pip install -r requirements.txt), "
                                         "or use --svg-only") from error
                    raise
            staged.rename(args.out)
    except (ValueError,OSError) as error:
        parser.exit(2,f"umbra: {error}\n")
    print(f"{args.out} | {spec.lat_label} | rise {spec.rise:.2f} mm | run {spec.run:.2f} mm")


if __name__ == "__main__":
    main()

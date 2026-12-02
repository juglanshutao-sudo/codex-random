"""Bind one or more generated editions as separate A4 puzzle/answer PDFs."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description='把一个或多个题包合并成独立的 A4 题册和答案册')
    parser.add_argument('editions', nargs='+', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    if not all(shutil.which(tool) for tool in ('inkscape', 'pdfunite')):
        parser.exit(2, '制 PDF 需要 Inkscape 与 Poppler pdfunite。也可直接打印题包内 SVG。\n')
    if args.out.exists():
        parser.exit(2, '请指定尚不存在的输出目录。\n')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as temp:
        stage = Path(temp).resolve()
        output = stage / 'output'
        output.mkdir()
        try:
            for name in ('puzzle', 'answer'):
                pages = []
                for i, folder in enumerate(args.editions):
                    svg = (folder / f'{name}.svg').resolve(strict=True)
                    pdf = stage / f'{name}-{i}.pdf'
                    subprocess.run(['inkscape', str(svg), '--export-text-to-path',
                                    '--export-filename', str(pdf)], check=True)
                    pages.append(str(pdf))
                subprocess.run(['pdfunite', *pages, str(output / f'{name}.pdf')], check=True)
            output.rename(args.out)
        except (OSError, subprocess.CalledProcessError) as error:
            parser.exit(2, f'合册失败：{error}\n')
    print(f'已制作两本各 {len(args.editions)} 页的 PDF：{args.out}')


if __name__ == '__main__':
    main()

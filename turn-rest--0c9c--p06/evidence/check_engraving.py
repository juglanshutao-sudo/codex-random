"""Optional MusicXML import check, run with Verovio 6.4.1 installed."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

def main():
    parser = argparse.ArgumentParser(description='验证 Verovio 重排后的实际页数和逐页小节数')
    parser.add_argument('edition',type=Path)
    args = parser.parse_args()
    try:
        import verovio
    except ImportError:
        parser.error('请在临时环境安装 verovio==6.4.1 后重试')
    toolkit = verovio.toolkit()
    toolkit.setOptions({'breaks':'encoded','inputFrom':'musicxml','pageWidth':2100,'pageHeight':2970})
    if not toolkit.loadFile(str(args.edition/'marked.musicxml')):
        parser.exit(1,'MusicXML 导入失败\n')
    expected = json.loads((args.edition/'plan.json').read_text(encoding='utf8'))['result']['sizes']
    actual = [len(ET.fromstring(toolkit.renderToSVG(p)).findall(".//*[@class='measure']"))
              for p in range(1,toolkit.getPageCount()+1)]
    print(f'Verovio {toolkit.getVersion()} · {args.edition.name}: {actual} / planned {expected}')
    if actual != expected:
        parser.exit(1,'实际页面与计划不符。请检查输出谱内断页。\n')

if __name__ == '__main__':
    main()

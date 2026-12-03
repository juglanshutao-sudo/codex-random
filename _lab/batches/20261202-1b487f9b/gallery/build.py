"""Build the offline gallery data from this batch's canonical project records."""
import argparse
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCH = HERE.parent
ROOT = BATCH.parents[2]
CATEGORIES = dict(A='视觉与交互作品', B='完整游戏', C='实用软件', D='创作工具',
                  E='AI 工作流', F='工程与科研', G='基础系统')
IMAGE = {'.png', '.webp', '.jpg', '.jpeg', '.svg'}
AUDIO = {'.mp3', '.ogg', '.opus', '.flac', '.wav'}
VIDEO = {'.mp4', '.webm'}


def preview_for(directory, demo, explicit):
    if explicit:
        candidate = directory / explicit
        if not candidate.is_file():
            raise ValueError(f'Missing preview {candidate}')
        return candidate
    if demo.suffix.lower() in IMAGE | AUDIO | VIDEO:
        return demo
    images = [p for p in directory.rglob('*') if p.suffix.lower() in IMAGE
              and ('evidence' in p.parts or 'demo' in p.parts or 'results' in p.parts)]
    def priority(path):
        name = path.as_posix().lower()
        return ('desktop' not in name, 'final' not in name and 'v3' not in name,
                'mobile' in name, 'png' not in name, name)
    return min(images, key=priority, default=None)


def record(topic):
    directory = ROOT / topic['project_path']
    spec = json.loads((directory / 'project.json').read_text())
    demo = directory / spec['demo']
    if not demo.exists():
        raise ValueError(f'Missing demo {demo}')
    preview = preview_for(directory, demo, spec.get('gallery_preview'))
    suffix = preview.suffix.lower() if preview else ''
    media = 'img' if suffix in IMAGE else 'audio' if suffix in AUDIO else 'video' if suffix in VIDEO else None
    action = {'.html':'打开作品', '.pdf':'打开印刷文件'}.get(demo.suffix.lower(), '打开演示材料')
    if demo.suffix.lower() in AUDIO | VIDEO:
        action = '打开演示录制'
    category = CATEGORIES[spec['category']]
    return dict(slot=topic['slot'], title=spec['title'], path=topic['project_path'],
                category=category, summary=spec['core_mechanism'], status=spec['status'],
                demo=spec['demo'],
                readableDemo=f'gallery/{topic["slot"]}-sample.html' if demo.suffix.lower() == '.txt' else None,
                action=action, run=spec['run'], review=spec['review'],
                media=media, preview=preview.relative_to(directory).as_posix() if media else None,
                search=' '.join([topic['slot'], spec['title'], spec['core_mechanism'],
                                 category, topic['purpose'], *spec.get('keywords', [])]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    topics = json.loads((BATCH / 'topics.json').read_text())
    payload = [record(t) for t in topics]
    data = 'window.batchWorks = ' + json.dumps(payload, indent=2, ensure_ascii=False) + ';\n'
    outputs = {HERE / 'records.js': data}
    for work in payload:
        if not work['readableDemo']:
            continue
        source = ROOT / work['path'] / work['demo']
        title = escape(work['title'])
        content = escape(source.read_text(encoding='utf-8'))
        raw = '../../../../' + work['path'] + '/' + work['demo']
        outputs[BATCH / work['readableDemo']] = (
            '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title} · 实际输出</title><link rel="stylesheet" href="style.css">'
            f'<body class="reading"><p><a href="../index.html#{work["slot"]}">返回作品</a></p>'
            f'<h1>{title}</h1><pre class="output">{content}</pre>'
            f'<p><a href="{escape(raw)}" download>保存原始文本</a></p></body></html>\n')
    for target, rendered in outputs.items():
        if args.check:
            if not target.is_file() or target.read_text() != rendered:
                raise SystemExit(f'Gallery output is stale: {target.name}')
        else:
            target.write_text(rendered)

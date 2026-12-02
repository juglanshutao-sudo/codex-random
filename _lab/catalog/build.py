"""Rebuild the lab catalogue from project records and legacy README introductions."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CATEGORIES = dict(A='视觉与交互作品', B='完整游戏', C='实用独立软件', D='创作工具',
                  E='AI 工作流', F='工程与科研', G='基础系统')


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def legacy(directory, source):
    lines = source.read_text(encoding='utf-8').splitlines()
    title = next((s[2:] for s in lines if s.startswith('# ')), directory.name)
    body = next((s for s in lines[1:] if len(s.strip()) >= 18
                 and not s.lstrip().startswith(('#', '[', '!', '|', '<', '`', '- ', '**['))), '')
    return dict(title=title, summary=body, category='历史', status='历史收录',
                source=source.relative_to(ROOT).as_posix(), source_sha256=digest(source))


def records():
    output = []
    directories = list(ROOT.iterdir())
    projects = ROOT / "projects"
    if projects.is_dir():
        directories.extend(meta.parent for meta in projects.glob("*/project.json"))
    for directory in sorted(directories):
        if not directory.is_dir() or directory.name.startswith(('.', '_')):
            continue
        meta = directory / 'project.json'
        readme = directory / 'README.md'
        if meta.exists():
            data = json.loads(meta.read_text())
            row = dict(title=data.get('title') or data.get('name') or directory.name,
                       summary=data.get('core_mechanism') or data.get('summary') or '',
                       category=data.get('category') or '其他', status=data.get('status') or '见项目',
                       source=meta.relative_to(ROOT).as_posix(), source_sha256=digest(meta))
            for key in ('project_id','version','review','demo','run','batch_id'):
                if key in data:
                    row[key] = data[key]
            keywords = data.get('keywords')
            if isinstance(keywords, list):
                terms = [term.strip() for term in keywords if isinstance(term, str) and term.strip()]
                if terms:
                    row['keywords'] = terms
        elif readme.is_file():
            row = legacy(directory, readme)
        else:
            continue
        row['path'] = directory.relative_to(ROOT).as_posix()
        output.append(row)
    return output


def render(rows):
    lines = ['# 实验室作品索引', '',
             '按类别浏览，或在本页搜索机制、用途和名称。历史条目从各自 README 提取，保留原作的运行与展示入口。源码和证据以对应项目目录为准。', '']
    for key in [*CATEGORIES, *sorted({str(r['category']) for r in rows} - set(CATEGORIES))]:
        group = [r for r in rows if r['category'] == key]
        if not group:
            continue
        lines.extend([f"## {CATEGORIES.get(key, key)}（{len(group)}）", ''])
        for row in group:
            link = '../../' + quote(row['path']) + '/'
            summary = ' '.join(str(row['summary']).split())
            summary = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', summary)
            text = f"- [{row['title']}]({link}) · {row['status']}。{summary}"
            if row.get('keywords'):
                text += ' · ' + '、'.join(row['keywords'])
            for field, label in [('demo','体验'),('review','审查')]:
                if isinstance(row.get(field),str) and row[field]:
                    text += f" [{label}]({link}{quote(row[field])})"
            lines.append(text)
        lines.append('')
    return {HERE/'README.md': '\n'.join(lines).rstrip()+'\n',
            HERE/'projects.json': json.dumps(rows, ensure_ascii=False, indent=2)+'\n'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='signal missing or stale output')
    check = parser.parse_args().check
    for path, result in render(records()).items():
        if check:
            if not path.exists() or result != path.read_text():
                raise SystemExit(f'Index needs rebuilding: {path.name}')
        else:
            path.write_text(result)


if __name__ == '__main__':
    main()

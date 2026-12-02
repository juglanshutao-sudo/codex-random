"""Offline print imposition for landscape sheets turned on the short edge."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile

import pymupdf as pdf

from folio import audit, impose
from sample import numbered
from print_objects import prepare_print_objects, print_summary

PAPER = {'a4': (297*72/25.4, 210*72/25.4), 'letter': (792, 612)}


def file_digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def table(plan):
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
    writer.writerow(['gathering','sheet','face','left','right'])
    for number, group in enumerate(plan['gatherings'], 1):
        for sheet_number, sheet in enumerate(group, 1):
            for face in ('front','back'):
                left, right = sheet[face]
                writer.writerow([number, sheet_number, face, left or '-', right or '-'])
    return stream.getvalue()


def export(source, plan, dest):
    width, height = PAPER[plan['paper']]
    with pdf.open() as output:
        for group in plan['gatherings']:
            for sheet in group:
                for face in ('front','back'):
                    page = output.new_page(width=width, height=height)
                    for side, number in enumerate(sheet[face]):
                        if number is None or not source[number - 1].get_contents():
                            continue
                        box = pdf.Rect(side * width/2, 0, (side+1) * width/2, height)
                        page.show_pdf_page(box, source, number-1, keep_proportion=True)
        output.set_metadata({'title': 'Gather Proof - landscape, short-edge duplex'})
        output.save(dest, garbage=4, deflate=True, no_new_id=True)


def check(directory, source=None):
    plan = json.loads((directory/'plan.json').read_text(encoding='utf-8'))
    reading = audit(plan)
    if not isinstance(plan.get('paper'), str) or plan['paper'] not in PAPER:
        raise ValueError('清单缺少支持的印刷纸型')
    if file_digest(directory/'print.pdf') != plan.get('print_sha256'):
        raise ValueError('print.pdf 内容与清单记录的 SHA-256 不符')
    if (directory/'sheets.tsv').read_text(encoding='utf-8') != table(plan):
        raise ValueError('逐张清单与书帖数据不符')
    with pdf.open(directory/'print.pdf') as rendered:
        width, height = PAPER[plan['paper']]
        if len(rendered) * 2 != len(reading):
            raise ValueError('拼版 PDF 纸面数量不符')
        for page in rendered:
            if abs(page.rect.width - width) > .05 or abs(page.rect.height - height) > .05:
                raise ValueError('拼版 PDF 纸面尺寸不符')
    visibility = (print_summary(plan['print_objects']) if 'print_objects' in plan
                  else '旧版清单未记录批注印刷标记，可从原稿重新生成以取得审查计数。')
    if source is not None:
        original = source.read_bytes()
        if hashlib.sha256(original).hexdigest() != plan.get('source_sha256'):
            raise ValueError('原稿 SHA-256 与这份清单不符，或清单未记录原稿摘要')
        with pdf.open(stream=original) as document:
            if prepare_print_objects(document) != plan.get('print_objects'):
                raise ValueError('原稿的批注印刷审查计数与清单不符')
        visibility += ' 原稿摘要及分类型审查计数已核对。'
    return (f"{plan['pages']} 页正文，{len(plan['gatherings'])} 帖，{len(reading)//4} 张纸，"
            f"尾部补白 {len(reading)-plan['pages']} 页。折后阅读顺序已核对。\n{visibility}")


def make(args):
    output = args.out
    if output.exists() or output.is_symlink():
        raise ValueError(f'输出路径已存在，请使用新目录：{output}')
    if args.sheets < 1:
        raise ValueError('每帖最多张数须为正整数')
    if args.pdf is None:
        plan = impose(args.pages, args.sheets, args.policy)
        source = numbered(args.pages)
        plan['print_objects'] = {}
    else:
        original_bytes = args.pdf.read_bytes()
        with pdf.open(stream=original_bytes) as original:
            if not original.is_pdf or original.needs_pass:
                raise ValueError('请输入可直接打开的 PDF 文件')
            plan = impose(len(original), args.sheets, args.policy)
            # Normalize each page's visible print appearance, including crop origin
            # and rotation, into an upright vector page before placing it on a sheet.
            plan['source_sha256'] = hashlib.sha256(original_bytes).hexdigest()
            plan['print_objects'] = prepare_print_objects(original)
            original.bake(annots=True, widgets=True)
            source = pdf.open('pdf', original.convert_to_pdf())
    with source:
        plan['paper'] = args.paper
        plan['source'] = str(args.pdf.name) if args.pdf else 'numbered proof'
        audit(plan)
        with tempfile.TemporaryDirectory(prefix='.gather-', dir=output.parent) as temporary:
            stage = Path(temporary)/'job'
            stage.mkdir()
            export(source, plan, stage/'print.pdf')
            plan['print_sha256'] = file_digest(stage/'print.pdf')
            (stage/'plan.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
            (stage/'sheets.tsv').write_text(table(plan), encoding='utf-8')
            summary = check(stage)
            # Reserve a fresh name atomically before publishing the checked folder.
            output.mkdir()
            try:
                os.replace(stage, output)
            except OSError:
                output.rmdir()
                raise
    print(summary)
    print(f'横向纸、双面短边翻转，每面打印一页。输出：{output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    create = actions.add_parser('make', help='生成双面拼版与逐张清单')
    source = create.add_mutually_exclusive_group(required=True)
    source.add_argument('--pdf', type=Path, help='按阅读顺序保存的原稿 PDF')
    source.add_argument('--pages', type=int, help='生成指定页数的原创编号试印样张')
    create.add_argument('--sheets', type=int, default=4, help='每帖最多纸张数，默认 4')
    create.add_argument('--policy', choices=['balance','pack'], default='balance', help='均摊纸张或填满前帖')
    create.add_argument('--paper', choices=PAPER, default='a4')
    create.add_argument('--out', type=Path, required=True, help='新建输出目录，父目录须存在')
    verify = actions.add_parser('check', help='重新打开保存的输出并核对清单与折后阅读顺序')
    verify.add_argument('directory', type=Path)
    verify.add_argument('--source', type=Path, help='用输入原稿重新核对摘要与各类型的印刷计数')
    args = parser.parse_args()
    try:
        if args.action == 'make':
            make(args)
        else:
            print(check(args.directory,args.source))
    except (OSError, RuntimeError, ValueError, pdf.FileDataError) as error:
        parser.exit(2, f'错误：{error}\n')


if __name__ == '__main__':
    main()

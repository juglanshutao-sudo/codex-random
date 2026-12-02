"""OCR Jury command-line entry point. Use python3 jury.py <command> -h."""
import argparse
import csv
import hashlib
import io
from pathlib import Path

from audit import audit
from channel import decode_line, fit, score
from review_policy import required_review
from storage import load, read_rows, save


def make_session(model, rows, fingerprint):
    lines = []
    for row in rows:
        decisions = decode_line(model, row)
        text = ''.join(d['choice'] for d in decisions)
        lines.append(dict(document=row['document'], line=row['line'], draft=text, text=text,
                          history=[], decisions=decisions))
    return dict(format='ocr-jury-session-1', model_sha256=fingerprint,
                sources=model['sources'], threshold=model['threshold'], lines=lines)


def disputes(session, line):
    return [(i, d) for i, d in enumerate(line['decisions'])
            if len(d['alternatives']) > 1 or d['weight'] < session['threshold']]


def review(session, doc=None, key=None, show_all=False, pending_only=False):
    if key and not doc:
        raise ValueError('--line requires --document')
    lines = [r for r in session['lines'] if (not doc or doc == r['document'])
             and (not key or key == r['line'])]
    if not lines:
        raise ValueError('unknown line')
    if pending_only:
        # Python's stable sort retains the input reading order within each urgency group.
        urgency = {'no-observations': 0, 'empty-consensus': 1, 'low-support': 2, '': 3}
        lines.sort(key=lambda r: urgency[required_review(r['decisions'],session['threshold'])])
    for r in lines:
        items = disputes(session, r)
        reason = required_review(r['decisions'], session['threshold'])
        pending = reason and not r['history']
        if pending_only and not pending:
            continue
        if not items and not pending and not key and not show_all:
            continue
        print(f"{r['document']} / {r['line']}    {'edited' if r['history'] else 'draft'}")
        print(f"  Current  {r['text']}")
        if reason in ('no-observations', 'empty-consensus'):
            outcome = 'RESOLVED' if r['history'] else 'REVIEW'
            print(f"  {outcome} [{reason}] Check the page. Use edit to transcribe the line "
                  "or confirm a blank with --text ''.")
        if key or show_all:
            for s in session['sources']:
                print(f"  {s:<8} {''.join(d['evidence'][s][0] for d in r['decisions'])}")
        for i, d in items:
            action = 'REVIEW' if d['weight'] < session['threshold'] else 'advisory'
            provenance = '  '.join(f'{s}@{offset if offset is not None else "-"}={v!r}'
                                   for s, (v,offset) in d['evidence'].items())
            if pending_only and not d['choice']:
                action += ' proposed deletion'
            print(f"    [{i}] {action}  {d['choice']!r} {d['weight']:.3f}  {provenance}")
        print()


def export(session):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
    writer.writerow(['document','line','text','status','draft_review_columns','draft_disputes'])
    for r in session['lines']:
        deferred = sum(d['weight'] < session['threshold'] for d in r['decisions'])
        conflicts = sum(len(d['alternatives']) > 1 for d in r['decisions'])
        reason = required_review(r['decisions'], session['threshold'])
        status = 'human-reviewed' if r['history'] else ('needs-review' if reason else 'automatic')
        writer.writerow([r['document'],r['line'],r['text'],status,deferred,conflicts])
    return stream.getvalue()


def argument_parser():
    parser = argparse.ArgumentParser(description='Reconcile and audit aligned OCR line alternatives offline.')
    commands = parser.add_subparsers(dest='command', required=True)
    train = commands.add_parser('train', help='fit on train rows and select policy on calibration rows')
    train.add_argument('data')
    train.add_argument('output')
    train.add_argument('--sources', nargs='+', default=['gray','binary','unsharp'])
    for name, description in [('decode','build an editable session from unlabeled source lines'),
                              ('evaluate','score held-out test pages in labeled TSV'),
                              ('audit','report line routing, column confidence and missing gold by document')]:
        p = commands.add_parser(name, help=description)
        p.add_argument('model')
        p.add_argument('data')
        p.add_argument('output')
    inspect = commands.add_parser('inspect', help='read disputes, source offsets and review flags')
    inspect.add_argument('session')
    inspect.add_argument('--document')
    inspect.add_argument('--line')
    mode = inspect.add_mutually_exclusive_group()
    mode.add_argument('--pending', action='store_true',help='only unresolved mandatory checks; unread lines first')
    mode.add_argument('--all', action='store_true',help='include unanimous lines and all source readings')
    edit = commands.add_parser('edit', help='save a reviewed line in a NEW session, retaining history')
    for arg in ('session','document','line','output'):
        edit.add_argument(arg)
    for arg in ('text','reason','editor'):
        edit.add_argument('--'+arg, required=True)
    out = commands.add_parser('export', help='export current text with review status')
    out.add_argument('session')
    out.add_argument('output')
    return parser


def main():
    parser = argument_parser()
    a = parser.parse_args()
    try:
        if a.command == 'train':
            model = fit(read_rows(a.data,a.sources,labeled=True), a.sources)
            save(a.output,model)
        elif a.command in ('decode','evaluate','audit'):
            model = load(a.model,'ocr-jury-channel-1')
            rows = read_rows(a.data,model['sources'],labeled=a.command != 'decode')
            if a.command == 'audit':
                save(a.output,audit(model,rows))
            elif a.command == 'evaluate':
                save(a.output,score(model,rows))
            else:
                digest = hashlib.sha256(Path(a.model).read_bytes()).hexdigest()
                save(a.output,make_session(model,rows,digest))
        else:
            session = load(a.session,'ocr-jury-session-1')
            if a.command == 'inspect':
                review(session,a.document,a.line,a.all,a.pending)
            elif a.command == 'export':
                save(a.output,export(session),raw=True)
            else:
                matches = [r for r in session['lines'] if (r['document'],r['line']) == (a.document,a.line)]
                if len(matches) != 1:
                    raise ValueError('unknown document/line')
                if any(ord(c)<32 or ord(c)==127 for c in a.text) or len(a.text)>512:
                    raise ValueError('edited text must be one line of at most 512 code points')
                if not a.editor.strip() or not a.reason.strip():
                    raise ValueError('supply an editor identifier and a reason')
                line = matches[0]
                line['history'].append(dict(editor=a.editor,reason=a.reason,before=line['text'],after=a.text))
                line['text'] = a.text
                save(a.output,session)
    except (OSError,ValueError,KeyError,csv.Error) as exc:
        parser.exit(2,f'OCR Jury: {exc}\n')


if __name__ == '__main__':
    main()

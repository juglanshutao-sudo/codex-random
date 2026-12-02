import argparse
import json
import sys

from . import __version__
from .chunker import DEFAULT, build_native
from .errors import VaultError
from .repository import Repository, initialize
from .recovery import recover
from .restore import restore
from .snapshots import capture, diff, list_snapshots, load_tree, verify


def parser():
    p = argparse.ArgumentParser(prog='boundary-vault', description='Unencrypted local content-addressed directory snapshots (Linux).')
    p.add_argument('--version', action='version', version=__version__)
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('build', help='compile the bundled C++20 chunker')
    init = sub.add_parser('init', help='create a new local repository')
    init.add_argument('repo')
    init.add_argument('--mode', choices=('fastcdc', 'gear', 'fixed'), default='fastcdc')
    for key in ('min', 'avg', 'max', 'normalization'):
        init.add_argument('--' + key, type=int, default=DEFAULT[key])
    snap = sub.add_parser('snapshot', help='capture ordinary files/directories, rejecting symlinks and special files')
    snap.add_argument('repo')
    snap.add_argument('source')
    snap.add_argument('--label', default='')
    snap.add_argument('--read-buffer', type=int, default=65536)
    listing = sub.add_parser('list', help='list published snapshots')
    listing.add_argument('repo')
    delta = sub.add_parser('diff', help='compare content, metadata and chunk reuse')
    delta.add_argument('repo')
    delta.add_argument('old')
    delta.add_argument('new')
    check = sub.add_parser('verify', help='verify metadata, chunks and reconstructed file hashes')
    check.add_argument('repo')
    check.add_argument('snapshot', nargs='?')
    check.add_argument('--all', action='store_true')
    unpack = sub.add_parser('restore', help='verify and restore into an absent destination directory')
    unpack.add_argument('repo')
    unpack.add_argument('snapshot')
    unpack.add_argument('--into', required=True)
    show = sub.add_parser('inspect', help='inspect validated tree metadata and chunk boundaries')
    show.add_argument('repo')
    show.add_argument('snapshot')
    show.add_argument('--path')
    recovery = sub.add_parser('recover', help='inspect interruption residue; --apply explicitly cleans verified unreachable entries')
    recovery.add_argument('repo')
    recovery.add_argument('--apply', action='store_true', help='remove the freshly validated unreferenced entries under an exclusive lock')
    recovery.add_argument('--expect-plan', help='require the exact token from a previous dry-run')
    return p


def run(args):
    if args.command == 'build':
        return build_native(), 0
    if args.command == 'init':
        params = dict(DEFAULT)
        params.update({key: getattr(args, key) for key in ('mode', 'min', 'avg', 'max', 'normalization')})
        return initialize(args.repo, params), 0
    with Repository(args.repo, write=args.command == 'snapshot' or
                    (args.command == 'recover' and args.apply)) as repo:
        if args.command == 'snapshot':
            return capture(repo, args.source, args.label, args.read_buffer), 0
        if args.command == 'list':
            return {'snapshots': list_snapshots(repo)}, 0
        if args.command == 'diff':
            return diff(repo, args.old, args.new), 0
        if args.command == 'verify':
            if args.all and args.snapshot is not None:
                raise VaultError('choose a snapshot or --all, not both')
            report = verify(repo, args.snapshot, args.all)
            return report, 0 if report['ok'] else 3
        if args.command == 'restore':
            return restore(repo, args.snapshot, args.into), 0
        if args.command == 'recover':
            report = recover(repo, args.apply, args.expect_plan)
            return report, 0 if report['ok'] else 3
        if args.command == 'inspect':
            sid = repo.resolve(args.snapshot)
            snapshot, entries = load_tree(repo, sid)
            if args.path is not None:
                if args.path not in entries:
                    raise VaultError('path not found in snapshot')
                entries = {args.path: entries[args.path]}
            return {'snapshot': sid, 'manifest': snapshot, 'entries': entries}, 0
    raise VaultError('unknown command')


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result, code = run(args)
        print(json.dumps(result, ensure_ascii=True, indent=2, sort_keys=True))
        return code
    except VaultError as exc:
        print(json.dumps({'error': exc.code, 'message': str(exc)}), file=sys.stderr)
        return exc.exit_code
    except OSError as exc:
        print(json.dumps({'error': 'io', 'message': str(exc)}), file=sys.stderr)
        return 4
    except KeyboardInterrupt:
        message = ('Cleanup interrupted; run recover again to inspect remaining residue.'
                   if args.command == 'recover' and args.apply else
                   'Command interrupted; no partial snapshot is published.')
        print(json.dumps({'error': 'interrupted', 'message': message}), file=sys.stderr)
        return 130

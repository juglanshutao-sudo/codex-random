"""Offline binary COBS capture tools. Stream offsets are zero-based bytes."""
import argparse
import json
import sys
from contextlib import nullcontext
from dataclasses import dataclass

DEFAULT_LIMIT = 1 << 20
READ_SIZE = 32768


@dataclass(frozen=True)
class Frame:
    """[start, end) includes the delimiter when present. offset identifies the fault."""
    start: int
    end: int
    payload: bytes | None
    error: str | None = None
    offset: int | None = None

    def record(self):
        row = dict(start=self.start, end=self.end)
        if self.error:
            row.update(error=self.error, offset=self.offset)
        else:
            row.update(size=len(self.payload))
        return row


def encode_chunks(chunks):
    """Encode one payload from byte chunks, yielding blocks and a final zero."""
    run = bytearray()
    after_full = False
    for chunk in chunks:
        for value in chunk:
            if value == 0:
                yield bytes([len(run) + 1]) + run
                run.clear()
                after_full = False
            else:
                run.append(value)
                if len(run) == 254:
                    yield b'\xff' + run
                    run.clear()
                    after_full = True
                else:
                    after_full = False
    if not after_full:
        yield bytes([len(run) + 1]) + run
    yield b'\0'


def _decode(body, start, end):
    if not body:
        return Frame(start, end, None, 'empty_body', start)
    payload = bytearray()
    cursor = 0
    while cursor < len(body):
        code = body[cursor]
        following = cursor + code
        if following > len(body):
            return Frame(start, end, None, 'short_block', start + cursor)
        payload.extend(body[cursor + 1:following])
        if code < 255 and following < len(body):
            payload.append(0)
        cursor = following
    return Frame(start, end, bytes(payload))


def receive(chunks, max_body=DEFAULT_LIMIT):
    """Yield Frame objects from bytes chunks, retaining at most max_body encoded bytes.

    A rejected interval closes at its delimiter or EOF. Its payload is None. Each
    chunk may contain several complete frames. Empty input chunks are ignored.
    """
    if type(max_body) is not int or max_body < 1:
        raise ValueError('max_body must be a positive integer')
    start = offset = 0
    body = bytearray()
    overflow = False
    for chunk in chunks:
        pos = 0
        while pos < len(chunk):
            delimiter = chunk.find(b'\0', pos)
            stop = len(chunk) if delimiter < 0 else delimiter
            if not overflow:
                if len(body) + stop - pos > max_body:
                    overflow = True
                    body.clear()
                else:
                    body.extend(memoryview(chunk)[pos:stop])
            if delimiter < 0:
                break
            end = offset + delimiter + 1
            if overflow:
                event = Frame(start, end, None, 'over_limit', start + max_body)
            else:
                event = _decode(body, start, end)
            body.clear()
            overflow = False
            start = end
            yield event
            pos = delimiter + 1
        offset += len(chunk)
    if start != offset:
        if overflow:
            yield Frame(start, offset, None, 'over_limit', start + max_body)
        else:
            yield Frame(start, offset, None, 'unterminated', offset)


def read_chunks(stream, size):
    read = getattr(stream, 'read1', stream.read)
    while chunk := read(size):
        yield chunk


def source(path):
    return nullcontext(sys.stdin.buffer) if path == '-' else open(path, 'rb')


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError('must be positive')
    return number


def main(argv=None):
    p = argparse.ArgumentParser(description='Read and write zero-delimited COBS captures.')
    sub = p.add_subparsers(dest='action', required=True)
    enc = sub.add_parser('encode', help='frame each input file, or stdin as one frame')
    enc.add_argument('files', nargs='*', metavar='FILE')
    for command, help_text in [('decode','concatenate valid payloads'),
                               ('inspect','write a JSON line for each interval')]:
        parser = sub.add_parser(command, help=help_text)
        parser.add_argument('file', nargs='?', default='-', help='capture file, default stdin')
        parser.add_argument('--max-body', type=positive, default=DEFAULT_LIMIT,
                            help='maximum encoded bytes before delimiter (default 1048576)')
        parser.add_argument('--chunk', type=positive, default=READ_SIZE, help='read size in bytes')
    args = p.parse_args(argv)
    try:
        if args.action == 'encode':
            if args.files.count('-') > 1:
                p.error('stdin may be used once')
            for filename in args.files or ['-']:
                with source(filename) as f:
                    for block in encode_chunks(read_chunks(f, READ_SIZE)):
                        sys.stdout.buffer.write(block)
            sys.stdout.buffer.flush()
            return 0
        rejected = False
        with source(args.file) as f:
            for event in receive(read_chunks(f, args.chunk), args.max_body):
                if event.error:
                    rejected = True
                if args.action == 'inspect':
                    print(json.dumps(event.record()), flush=True)
                elif event.error:
                    print(json.dumps(event.record()), file=sys.stderr, flush=True)
                else:
                    sys.stdout.buffer.write(event.payload)
                    sys.stdout.buffer.flush()
        return int(rejected)
    except OSError as exc:
        print(f'framejetty: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

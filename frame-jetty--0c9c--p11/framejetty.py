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


class RecordError(ValueError):
    """Length-prefixed archive contains an incomplete or over-limit record."""


def _read_up_to(stream, wanted):
    result = bytearray()
    while len(result) < wanted:
        part = stream.read(min(wanted - len(result), READ_SIZE))
        if not part:
            break
        result.extend(part)
    return bytes(result)


def read_records(stream, max_payload=DEFAULT_LIMIT):
    """Read u32 big-endian length + payload records from a blocking binary stream."""
    offset = 0
    if type(max_payload) is not int or max_payload < 1:
        raise ValueError('max_payload must be a positive integer')
    while header := _read_up_to(stream, 4):
        if len(header) != 4:
            raise RecordError(f'offset {offset}: short length, got {len(header)} of 4 bytes')
        length = int.from_bytes(header, 'big')
        if length > max_payload:
            raise RecordError(f'offset {offset}: payload length {length} over limit {max_payload}')
        payload = _read_up_to(stream, length)
        if len(payload) != length:
            raise RecordError(f'offset {offset}: short payload, got {len(payload)} of {length} bytes')
        yield payload
        offset += 4 + length


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError('must be positive')
    return number


def chunk_size(value):
    size = positive(value)
    if size > 16 * 1024 * 1024:
        raise argparse.ArgumentTypeError('read size must be 1..16777216 bytes')
    return size


def main(argv=None):
    p = argparse.ArgumentParser(description='Read and write zero-delimited COBS captures.')
    sub = p.add_subparsers(dest='action', required=True)
    enc = sub.add_parser('encode', help='frame each input file, or stdin as one frame')
    enc.add_argument('files', nargs='*', metavar='FILE')
    enc.add_argument('--records', action='store_true', help='read u32 big-endian length + payload records')
    enc.add_argument('--max-payload', type=positive, help='maximum input record size (default 1048576)')
    for command, help_text in [('decode','concatenate valid payloads'),
                               ('inspect','write a JSON line for each interval')]:
        parser = sub.add_parser(command, help=help_text)
        if command == 'decode':
            parser.add_argument('--records', action='store_true', help='prefix each payload with its u32 big-endian length')
        parser.add_argument('file', nargs='?', default='-', help='capture file, default stdin')
        parser.add_argument('--max-body', type=positive, default=DEFAULT_LIMIT,
                            help='maximum encoded bytes before delimiter (default 1048576)')
        parser.add_argument('--chunk', type=chunk_size, default=READ_SIZE, help='read size in bytes (1..16777216)')
    args = p.parse_args(argv)
    try:
        if args.action == 'encode':
            if args.files.count('-') > 1:
                p.error('stdin may be used once')
            if args.max_payload is not None and not args.records:
                p.error('--max-payload requires --records')
            for filename in args.files or ['-']:
                with source(filename) as f:
                    if args.records:
                        for payload in read_records(f, args.max_payload or DEFAULT_LIMIT):
                            sys.stdout.buffer.writelines(encode_chunks((payload,)))
                            sys.stdout.buffer.flush()
                    else:
                        sys.stdout.buffer.writelines(encode_chunks(read_chunks(f, READ_SIZE)))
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
                    if args.records:
                        length = len(event.payload)
                        if length >= 1 << 32:
                            raise RecordError(f'offset {event.start}: payload exceeds u32 record size')
                        sys.stdout.buffer.write(length.to_bytes(4, 'big'))
                    sys.stdout.buffer.write(event.payload)
                    sys.stdout.buffer.flush()
        return int(rejected)
    except RecordError as exc:
        print(f'framejetty: {exc}', file=sys.stderr)
        return 1
    except OSError as exc:
        print(f'framejetty: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

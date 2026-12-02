"""Read top-level headers, evaluate rules, and report physical mailbox targets."""
from email.errors import HeaderParseError
from email.header import decode_header
import re
from collections import defaultdict

from sieve_rules import Action, InputError


ASCII_MAP = str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz')
FIELD = re.compile(rb'[!-9;-~]+')
MAX_HEADER = 1024 * 1024


def decode_value(raw):
    text = raw.decode('utf-8', 'surrogateescape').strip(' \t')
    if '=?' not in text:
        return text
    try:
        return ''.join(part.decode(charset or 'utf-8') if isinstance(part, bytes) else part
                       for part, charset in decode_header(text))
    except (LookupError, UnicodeError, HeaderParseError):
        return text


def read_headers(stream, name):
    fields = defaultdict(list)
    size = line_no = 0
    field = None
    chunks = []
    while True:
        line = stream.readline(MAX_HEADER - size + 1)
        size += len(line)
        line_no += 1
        if size > MAX_HEADER:
            raise InputError(f'{name}:{line_no}: header exceeds 1 MiB')
        line = line.removesuffix(b'\n').removesuffix(b'\r')
        if line.startswith((b' ', b'\t')):
            if field is None:
                raise InputError(f'{name}:{line_no}: continuation without a header')
            chunks.append(line)
            continue
        if field is not None:
            fields[field].append(decode_value(b''.join(chunks)))
        if not line:
            return fields
        raw_name, sep, value = line.partition(b':')
        clean = raw_name.rstrip(b' \t')
        if not sep or not FIELD.fullmatch(clean):
            raise InputError(f'{name}:{line_no}: malformed header field')
        field = clean.decode('ascii').lower()
        chunks = [value]


def first_match(test, fields):
    fold = test.comparator == 'i;ascii-casemap'
    keys = [key.translate(ASCII_MAP) if fold else key for key in test.keys]
    for name in test.names:
        for index, value in enumerate(fields.get(name.translate(ASCII_MAP), ()), 1):
            value = value.translate(ASCII_MAP) if fold else value
            for i, key in enumerate(keys):
                if (key == value if test.mode == 'is' else key in value):
                    return {'header': name, 'occurrence': index, 'key': test.keys[i]}
    return None


def run(nodes, fields):
    branches, actions, folders = [], [], set()
    stopped = None

    def execute(block):
        nonlocal stopped
        for node in block:
            if isinstance(node, Action):
                command = node.token.value
                if command == 'stop':
                    stopped = node.token.line
                    return
                folder = node.folder if command == 'fileinto' else 'INBOX'
                if folder.translate(ASCII_MAP) == 'inbox':
                    folder = 'INBOX'
                folders.add(folder)
                actions.append({'kind': command, 'line': node.token.line, 'folder': folder})
                continue
            for arm in node.arms:
                witness = first_match(arm.test, fields) if arm.test else None
                taken = arm.test is None or witness is not None
                branches.append({'line': arm.token.line, 'branch': arm.token.value,
                                 'taken': taken, 'witness': witness})
                if taken:
                    execute(arm.body)
                    break
            if stopped is not None:
                return
    execute(nodes)
    if not actions:
        actions.append({'kind': 'implicit keep', 'line': None, 'folder': 'INBOX'})
        folders.add('INBOX')
    return {'folders': sorted(folders), 'branches': branches, 'actions': actions, 'stop_line': stopped}

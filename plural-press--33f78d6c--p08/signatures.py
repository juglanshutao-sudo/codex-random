"""Map portable output printf directives to numbered argument contracts."""
from dataclasses import dataclass
import re


class FormatError(ValueError):
    def __init__(self, offset, message):
        super().__init__(message)
        self.offset = offset


@dataclass(frozen=True)
class Argument:
    kind: str
    token: str
    offset: int


DIRECTIVE = re.compile(
    r"%(?:(?P<pos>[1-9][0-9]*)\$)?(?P<flags>[-+#0 'I]*)"
    r"(?P<width>\*(?:(?P<wpos>[1-9][0-9]*)\$)?|[1-9][0-9]*)?"
    r"(?:\.(?P<precision>\*(?:(?P<ppos>[1-9][0-9]*)\$)?|[0-9]*))?"
    r"(?:(?P<length>hh|ll|[hljztL])?(?P<conversion>[diouxXfFeEgGaAcspn])"
    r"|<PRI(?P<macro_conversion>[diouxX])(?P<macro_size>(?:FAST|LEAST)?(?:8|16|32|64)|MAX|PTR)>)"
)


def argument_kind(length, conv, offset):
    if conv in 'diouxXn' and length in ('', 'hh', 'h', 'l', 'll', 'j', 'z', 't'):
        size = {'': 'int', 'hh': 'char', 'h': 'short', 'l': 'long', 'll': 'long long',
                'j': 'intmax', 'z': 'size', 't': 'ptrdiff'}[length]
        if conv == 'n':
            return 'count pointer (' + size + ')'
        return ('signed ' if conv in 'di' else 'unsigned ') + size
    if conv in 'aAeEfFgG' and length in ('', 'l', 'L'):
        return 'long double' if length == 'L' else 'double'
    if conv in 'cs' and length in ('', 'l'):
        return ('wide ' if length else '') + ('character' if conv == 'c' else 'string')
    if conv == 'p' and not length:
        return 'pointer'
    raise FormatError(offset, f'unsupported conversion %{length}{conv}')


def signature(value):
    """Each argument has one compatible kind regardless of repeated positional use."""
    args = {}
    positional = None
    sequential_index = 1
    offset = 0
    while (offset := value.find('%', offset)) >= 0:
        if value.startswith('%%', offset):
            offset += 2
            continue
        match = DIRECTIVE.match(value, offset)
        if not match:
            raise FormatError(offset, f'invalid or unsupported directive near {value[offset:offset + 16]!r}')
        conv = match['conversion']
        if match['macro_size']:
            # Keep ABI-dependent widths symbolic. Only MAX is portably the j length.
            conv = match['macro_conversion']
            size = 'intmax' if match['macro_size'] == 'MAX' else 'PRI' + match['macro_size']
            kind = ('signed ' if conv in 'di' else 'unsigned ') + size
        else:
            kind = argument_kind(match['length'] or '', conv, offset)
        if conv == 'n' and (match['flags'] or match['width'] or match['precision'] is not None):
            raise FormatError(offset, 'flags, width and precision are unsupported on %n')
        uses = []
        for field, position in [('width', 'wpos'), ('precision', 'ppos')]:
            if (match[field] or '').startswith('*'):
                uses.append((match[position], 'signed int'))
        uses.append((match['pos'], kind))
        for position, kind in uses:
            numbered = position is not None
            if positional is not None and numbered != positional:
                raise FormatError(offset, 'numbered and sequential arguments are mixed')
            positional = numbered
            if numbered:
                if len(position) > 4 or int(position) > 4096:
                    raise FormatError(offset, 'argument number exceeds the supported limit of 4096')
                index = int(position)
            else:
                index = sequential_index
                sequential_index += 1
            if index in args and args[index].kind != kind:
                raise FormatError(offset, f'argument {index} used as both {args[index].kind} and {kind}')
            args.setdefault(index, Argument(kind, match[0], offset))
        offset = match.end()
    if positional and len(args) != max(args):
        missing = next(i for i in range(1, max(args)) if i not in args)
        raise FormatError(min(a.offset for idx, a in args.items() if idx > missing),
                          f'positional argument {missing} is skipped')
    return args

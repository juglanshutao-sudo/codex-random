"""Typed argument bindings for the supported POSIX C printf conversions."""
import re

class InvalidBinding(ValueError):
    """An argument addressing rule known to violate the contract."""


DIRECTIVE = re.compile(
    r'%(?:(?P<position>[1-9]\d*)\$)?[-+ #0\x27]*'
    r'(?P<width>\*(?:(?P<wpos>[1-9]\d*)\$)?|\d+)?'
    r'(?:\.(?P<precision>\*(?:(?P<ppos>[1-9]\d*)\$)?|\d*))?'
    r'(?P<length>hh|ll|[hljztL])?(?P<conversion>[diouxXfFeEgGaAcspn])'
)


def conversion_type(length, conversion):
    if conversion in 'diouxXn' and length in ('','hh','h','l','ll','j','z','t'):
        family = 'signed' if conversion in 'di' else 'count*' if conversion == 'n' else 'unsigned'
        return f'{length or "int"}:{family}'
    if conversion in 'aAeEfFgG' and length in ('','l','L'):
        return 'long double' if length == 'L' else 'double'
    if conversion in 'cs' and length in ('','l'):
        return ('wide ' if length else '') + ('character' if conversion == 'c' else 'string')
    if conversion == 'p' and not length:
        return 'pointer'
    raise ValueError(f'unsupported length/conversion {length}{conversion}')


def bindings(text):
    args, cursor, sequential = {}, 0, 1
    mode = None

    def bind(position, kind):
        nonlocal sequential, mode
        current = 'numbered' if position else 'sequential'
        if mode and mode != current:
            raise InvalidBinding('mixed numbered and sequential arguments')
        mode = current
        number = int(position) if position else sequential
        sequential += int(position is None)
        if number in args and args[number] != kind:
            raise InvalidBinding(f'argument {number} has conflicting types')
        args[number] = kind

    while (offset := text.find('%', cursor)) >= 0:
        if text.startswith('%%', offset):
            cursor = offset + 2
            continue
        match = DIRECTIVE.match(text, offset)
        if not match:
            raise ValueError(f'unsupported directive at character {offset + 1}')
        for field, position in [('width', 'wpos'), ('precision', 'ppos')]:
            if (match[field] or '').startswith('*'):
                bind(match[position], 'int:signed')
        bind(match['position'], conversion_type(match['length'] or '', match['conversion']))
        cursor = match.end()
    if args and len(args) != max(args):
        raise InvalidBinding('gap in numbered arguments')
    return args

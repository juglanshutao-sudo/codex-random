"""Project EBU TTI text to Unicode and keep positions of formatting and accents."""
import unicodedata

TABLES = {'00': 'Latin', '01': 'Cyrillic', '02': 'Arabic', '03': 'Greek', '04': 'Hebrew'}
CODECS = {'01': 'iso8859_5', '02': 'iso8859_6', '03': 'iso8859_7', '04': 'iso8859_8'}
# Tech 3264 Appendix 2, table 00. NUL marks unassigned positions.
UPPER = {
    0xA: '\xa0¡¢£$¥\0§\0‘“«←↑→↓',
    0xB: '°±²³×µ¶·÷’”»¼½¾¿',
    0xD: '―¹®©™♪¬¦\0\0\0\0⅛⅜⅝⅞',
    0xE: 'ΩÆĐạĦ\0ĲĿŁØŒọÞŦŊŉ',
    0xF: 'ĸæđðħıĳŀłøœßþŧŋ\xad',
}
MARKS = {0xC1: '\u0300', 0xC2: '\u0301', 0xC3: '\u0302', 0xC4: '\u0303',
         0xC5: '\u0304', 0xC6: '\u0306', 0xC7: '\u0307', 0xC8: '\u0308',
         0xCA: '\u030a', 0xCB: '\u0327', 0xCC: '\u0331', 0xCD: '\u030b',
         0xCE: '\u0328', 0xCF: '\u030c'}
SPACING = dict(zip(MARKS, '`´^~¯˘˙¨˚¸_˝˛ˇ'))
TELETEXT = ('alpha black;alpha red;alpha green;alpha yellow;alpha blue;alpha magenta;'
            'alpha cyan;alpha white;flash;steady;end box;start box;normal height;'
            'double height;double width;double size;mosaic black;mosaic red;'
            'mosaic green;mosaic yellow;mosaic blue;mosaic magenta;mosaic cyan;'
            'mosaic white;conceal;contiguous mosaic;separated mosaic;escape;'
            'black background;new background;hold mosaic;release mosaic').split(';')
OPEN = ['italics on', 'italics off', 'underline on', 'underline off', 'box on', 'box off']


def character(value, table):
    if value == 0x7f:
        return None
    if table == '00':
        if value < 0x7f:
            return '¤' if value == 0x24 else chr(value)
        row = UPPER.get(value >> 4)
        if row and row[value % 16] != '\0':
            return row[value % 16]
        return None
    # Modern ISO 8859 codecs include positions that were empty in Tech 3264.
    if (table == '03' and value in (0xa4, 0xa5, 0xaa)
            or table == '04' and value in (0xfd, 0xfe)):
        return None
    if table in ('03', '04') and value == 0xaf:
        return '―' if table == '03' else '¯'
    try:
        return bytes([value]).decode(CODECS[table])
    except UnicodeDecodeError:
        return None


def extract(stream, table, display, report, trace=None):
    """Stream of (byte, absolute offset). Tokens index the Unicode projection."""
    text, controls, accents = [], [], []
    if table not in TABLES:
        return None, [], []
    i = index = 0
    while i < len(stream):
        start = i
        value, offset = stream[i]
        i += 1
        if value == 0x8a:
            glyph = '\n'
        elif value < 0x20 or 0x80 <= value <= 0x85:
            is_teletext = value < 0x20
            name = TELETEXT[value] if is_teletext else OPEN[value - 0x80]
            control = {'offset': offset, 'at': index, 'hex': f'{value:02x}', 'name': name}
            controls.append(control)
            if trace is not None and trace['offset'] == offset:
                trace.update(control=control)
            if display == '0' and is_teletext or display in ('1', '2') and not is_teletext:
                report('control_mode', offset, f'{name} conflicts with display mode {display}.')
            continue
        elif table == '00' and value in MARKS:
            if i < len(stream) and (stream[i][0] == 32 or chr(stream[i][0]).isascii()
                                    and chr(stream[i][0]).isalpha()):
                base, next_offset = stream[i]
                i += 1
                glyph = (SPACING[value] if base == 32 else
                         unicodedata.normalize('NFC', chr(base) + MARKS[value]))
                accents.append({'at': index, 'text': glyph, 'offsets': [offset, next_offset]})
            else:
                report('unpaired_accent', offset, f'Floating accent {value:02x} has no base.')
                glyph = '�'
        elif 0x86 <= value <= 0x9f:
            report('reserved_control', offset, f'Reserved control {value:02x}.')
            glyph = '�'
        else:
            glyph = character(value, table)
            if glyph is None:
                report('unassigned_character', offset, f'{value:02x} is unassigned in CCT {table}.')
                glyph = '�'
        if trace is not None:
            offsets = [pos for _, pos in stream[start:i]]
            if trace['offset'] in offsets:
                trace.update(glyph=glyph, text_index=index, source_offsets=offsets)
        text.append(glyph)
        index += len(glyph)
    return ''.join(text), controls, accents

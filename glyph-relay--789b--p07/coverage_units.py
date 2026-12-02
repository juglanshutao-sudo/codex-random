"""Canonical font-coverage units used by both audit and offline inspection."""
import unicodedata

def cp(value):
    return f'U+{value:04X}'

def selector(value):
    return 0xFE00 <= value <= 0xFE0F or 0xE0100 <= value <= 0xE01EF

def invisible(value):
    # Explicit non-printing layout inputs. Mongolian FVS uses contextual shaping.
    return (value in {0x00AD, 0x034F, 0x061C, 0x180B, 0x180C, 0x180D, 0x180E, 0x180F, 0xFEFF}
            or 0x200B <= value <= 0x200F or 0x202A <= value <= 0x202E
            or 0x2060 <= value <= 0x2064 or 0x2066 <= value <= 0x206F
            or 0xE0020 <= value <= 0xE007F
            or unicodedata.category(chr(value)) in {'Cc','Zl','Zp'})

def coverage_units(values):
    """Yield (kind, codepoints), including the layout inputs excluded from cmap."""
    i = 0
    while i < len(values):
        value = values[i]
        if selector(value):
            yield 'unpaired-selector', (value,)
        elif invisible(value):
            yield 'layout', (value,)
        elif i + 1 < len(values) and selector(values[i+1]):
            yield 'variation', (value,values[i+1])
            i += 1
        else:
            yield 'base', (value,)
        i += 1

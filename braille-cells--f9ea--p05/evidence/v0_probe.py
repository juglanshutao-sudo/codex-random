"""Source-pinned feasibility experiment. Run with Python 3 and network access."""
import hashlib
import json
import urllib.request

# At each Unicode six-dot mask index, store its North American ASCII character.
ASCII_BY_MASK = " A1B'K2L@CIF/MSP\"E3H9O6R^DJG>NTQ,*5<-U8V.%[$+X!&;:4\\0Z7(_?W]#Y)="

TABLE_URL = 'https://raw.githubusercontent.com/liblouis/liblouis/a03664ec0f5d3df0960fe1350e443c6bc11a4d4d/tables/en-us-brf.dis'
VOLUMES = [
    ('https://brailleauthority.org/sites/default/files/ipa/ipa-tactilepp.brf',
     'b8227548db9045a3c01e7f9d0c82195fe4da872ae87e68b084492386867f35a0',
     (13, 28, 25)),
    ('https://brailleauthority.org/sites/default/files/ipa/ipa_ueb.brf',
     '2ddd7ece1349b23c1a9c64ff49afda75931870db791e6cf587d83de1195ef9cd',
     (116, 40, 25)),
]


def fetch(url, expected_hash):
    with urllib.request.urlopen(url, timeout=20) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected_hash:
        raise ValueError(f'Upstream bytes changed for {url}, received {digest}')
    return data


def run():
    table = fetch(TABLE_URL, '47ff9400f4b8a0206b0c1942e13c32b539d17ec099dcd1097873a1b9f5cb8b3c')
    cells = {}
    for line in table.decode().splitlines():
        if line.startswith('display '):
            _, value, dots = line.split()
            char = {r'\s': ' ', r'\\': '\\'}.get(value, value)
            mask = sum(1 << (int(dot) - 1) for dot in dots if dot != '0')
            cells[mask] = char
    if ''.join(cells[index] for index in range(64)) != ASCII_BY_MASK:
        raise ValueError('Independent dot-number reference disagrees with cell map')
    direct = {ord(glyph): 0x2800 + mask for mask, glyph in enumerate(ASCII_BY_MASK)}
    inverse = {value: key for key, value in direct.items()}
    results = []
    for url, digest, expected in VOLUMES:
        data = fetch(url, digest)
        unexpected = set(data) - direct.keys() - {10, 12, 13}
        if unexpected:
            raise ValueError(f'Unexpected bytes in reference volume: {unexpected}')
        pages = data.split(b'\x0c')
        if pages[-1] != b'':
            raise ValueError('Expected final page terminator in reference volume')
        lines_by_page = [page.splitlines() for page in pages[:-1]]
        measured = (len(lines_by_page), max(len(line) for lines in lines_by_page for line in lines),
                    max(map(len, lines_by_page)))
        if measured != expected:
            raise ValueError(f'Geometry disagrees with publication: {measured!r} vs {expected!r}')
        utf8 = data.decode('ascii').translate(direct).encode('utf-8')
        restored = utf8.decode('utf-8').translate(inverse).encode('ascii')
        if data != restored:
            raise ValueError('Round trip changed reference bytes')
        results.append({'source': url, 'source_sha256': digest, 'source_bytes': len(data),
                        'utf8_bytes': len(utf8), 'utf8_sha256': hashlib.sha256(utf8).hexdigest(),
                        'form_feeds': data.count(b'\x0c'), 'pages': measured[0],
                        'max_width_cells': measured[1], 'max_height_lines': measured[2],
                        'restored_identical': True})
    return {'verified_mappings': len(cells), 'reference_table': TABLE_URL, 'volumes': results}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))

"""Take Roll • derive a daily location sound report from RIFF/WAVE and iXML."""
import argparse
import csv
import os
import shutil
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from contextlib import ExitStack
from fractions import Fraction
from pathlib import Path


class InvalidWave(ValueError):
    """Structural error with the header or chunk offset in the message."""


def chunks(stream, size):
    """Yield validated (id, payload offset, length). Never read the audio payload."""
    stream.seek(0)
    header = stream.read(12)
    if len(header) != 12 or header[:4] != b'RIFF' or header[8:] != b'WAVE':
        raise InvalidWave("Expected little-endian RIFF/WAVE header at byte 0")
    end = 8 + struct.unpack_from('<I', header, 4)[0]
    if end < 12:
        raise InvalidWave(f"Invalid RIFF end {end}, before WAVE header ends")
    pos = 12
    while pos < end:
        stream.seek(pos)
        header = stream.read(8)
        if len(header) != 8 or pos + 8 > end:
            raise InvalidWave(f"Incomplete chunk header at byte {pos}")
        name, length = struct.unpack('<4sI', header)
        payload = pos + 8
        next_pos = payload + length + length % 2
        if next_pos > min(end, size):
            raise InvalidWave(f"Chunk {name!r} at byte {pos} declares {length} bytes beyond RIFF or physical end")
        yield name, payload, length
        pos = next_pos


TABLES = {
    'clips': 'file status project tape scene take circled note description originator originator_ref date origination_time start_sample channels rate_hz container_bits valid_bits channel_mask frames duration_fraction duration_s format ixml_state bext_state',
    'channels': 'file file_channel recorder_input name function',
    'sources': 'file file_channel field value source offset',
    'diagnostics': 'file severity code offset detail',
}
PCM_SUBTYPE = bytes.fromhex('01000000 0000 1000 8000 00aa00389b71')
MAX_XML = 4 * 1024 * 1024
PRODUCTION_FIELDS = {'project': 'PROJECT', 'tape': 'TAPE', 'scene': 'SCENE', 'take': 'TAKE',
                     'circled': 'CIRCLED', 'note': 'NOTE'}


class NoDoctype(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("iXML contains a document type declaration")


class Clip:
    def __init__(self, name):
        self.row = {'file': name, 'status': 'ok', 'ixml_state': 'absent', 'bext_state': 'absent'}
        self.channels = []
        self.sources = []
        self.diagnostics = []
        self.clocks = []

    def issue(self, level, code, detail, offset=''):
        self.diagnostics.append(dict(file=self.row['file'], severity=level, code=code, offset=offset, detail=detail))
        if self.row['status'] == 'ok' or level == 'error':
            self.row['status'] = level

    def trace(self, field, value, source, offset, channel=''):
        self.sources.append(dict(file=self.row['file'], file_channel=channel, field=field,
                                 value=value, source=source, offset=offset))

    def put(self, dest, field, value, source, offset):
        dest[field] = value
        self.trace(field, value, source, offset, dest.get('file_channel', ''))

    def technical(self, header, offset, size, data):
        if len(header) < 16:
            self.issue('error', 'FMT_SHORT', 'fmt chunk is shorter than 16 bytes', offset)
            return
        tag, count, rate, byte_rate, align, bits = struct.unpack_from('<HHIIHH', header)
        self.put(self.row, 'format', f'0x{tag:04x}', 'fmt.wFormatTag', offset)
        if tag == 0xfffe:
            if len(header) < 40:
                self.issue('error','EXTENSIBLE_SHORT','Extensible fmt needs its full 40-byte header',offset)
                return
            extension, precision, mask = struct.unpack_from('<HHI',header,16)
            if extension < 22 or extension > size-18 or precision == 0 or precision > bits:
                self.issue('error','EXTENSIBLE_LAYOUT','Invalid cbSize or valid bits in extensible fmt',offset)
                return
            if header[24:40] != PCM_SUBTYPE:
                self.issue('error','FORMAT_UNSUPPORTED','Extensible subformat is outside integer PCM',offset+24)
                return
            self.put(self.row,'valid_bits',precision,'fmt.Samples.wValidBitsPerSample',offset+18)
            self.put(self.row,'channel_mask',f'0x{mask:08x}','fmt.dwChannelMask',offset+20)
            if mask and mask.bit_count() != count:
                self.issue('warning','SPEAKER_MASK','Speaker mask bit count differs from channel count',offset+20)
        elif tag != 1:
            self.issue('error', 'FORMAT_UNSUPPORTED', f'Format tag 0x{tag:04x} is outside supported integer PCM', offset)
            return
        if not (0 < count <= 1024 and rate > 0 and bits in (8,16,24,32) and
                align == count * (bits//8) and byte_rate == rate*align):
            self.issue('error', 'FMT_LAYOUT', 'Invalid PCM channels, bit width, block alignment or byte rate', offset)
            return
        for field, value, source in [('channels',count,'nChannels'), ('rate_hz',rate,'nSamplesPerSec'),
                                     ('container_bits',bits,'wBitsPerSample')]:
            self.put(self.row, field, value, 'fmt.' + source, offset)
        self.channels = [dict(file=self.row['file'], file_channel=n) for n in range(1, count+1)]
        if data is None:
            return
        data_offset, length = data
        frames, remainder = divmod(length, align)
        if remainder:
            self.issue('error', 'PARTIAL_FRAME', f'{length} audio bytes leave {remainder} unaligned bytes', data_offset)
            return
        duration = Fraction(frames, rate)
        self.put(self.row,'frames',frames,'data.size / fmt.nBlockAlign',data_offset)
        self.put(self.row,'duration_fraction',str(duration),'frames / fmt.nSamplesPerSec',data_offset)
        self.put(self.row,'duration_s',f'{float(duration):.9f}','frames / fmt.nSamplesPerSec (rounded)',data_offset)

    def broadcast(self, payload, size, offset):
        if size < 602:
            self.row['bext_state'] = 'invalid'
            self.issue('warning','BEXT_SHORT',f'bext needs 602 fixed bytes, found {size}',offset)
            return
        self.row['bext_state'] = 'read'
        pos = 0
        for field, width in [('description',256),('originator',32),('originator_ref',32),('date',10),('origination_time',8)]:
            raw = payload[pos:pos+width].split(b'\0')[0].rstrip(b' ')
            if raw:
                try:
                    value = raw.decode('ascii')
                except UnicodeDecodeError:
                    value = raw.decode('ascii', 'backslashreplace')
                    self.issue('warning','BEXT_ENCODING',f'{field} contains non-ASCII bytes, shown as escapes',offset+pos)
                self.put(self.row, field, value, 'bext.'+field, offset+pos)
            pos += width
        clock = struct.unpack_from('<Q',payload,338)[0]
        self.clocks.append(clock)
        self.trace('start_sample',clock,'bext.TimeReference',offset+338)

    def xml_value(self, node, tag, field, source, offset, channel=''):
        nodes = node.findall(tag)
        values = [element.text or '' for element in nodes]
        numeric = field in {'file_channel', 'recorder_input', 'track_count', 'clock_HIGH', 'clock_LOW'}
        nonempty = {v.strip() if numeric else v for v in values if v.strip()}
        if len(nodes) > 1:
            for i, value in enumerate(values, 1):
                self.trace(field, value, f'{source}/{tag}[{i}]', offset, channel)
            self.issue('warning','DUPLICATE_TAG',f'{source}/{tag} occurs {len(nodes)} times',offset)
        if len(nonempty) == 1:
            return next(iter(nonempty))
        return ''

    def metadata(self, payload, offset):
        try:
            root = ET.fromstring(payload.rstrip(b'\0'), ET.XMLParser(target=NoDoctype()))
            if root.tag != 'BWFXML':
                raise ValueError('Expected BWFXML root')
        except (ET.ParseError, ValueError, LookupError) as exc:
            self.row['ixml_state'] = 'invalid'
            self.issue('warning', 'IXML_INVALID', str(exc), offset)
            return
        self.row['ixml_state'] = 'read'
        for field, tag in PRODUCTION_FIELDS.items():
            val = self.xml_value(root, tag, field, 'BWFXML', offset)
            if val:
                self.put(self.row, field, val, 'BWFXML/'+tag, offset)
        clock_parts = [self.xml_value(root,'BEXT/BWF_TIME_REFERENCE_'+part,'clock_'+part,'BWFXML',offset)
                       for part in ('HIGH','LOW')]
        if any(clock_parts):
            high, low = (as_uint(part, 2**32-1) for part in clock_parts)
            if high is not None and low is not None:
                clock = (high << 32) + low
                self.clocks.append(clock)
                self.trace('start_sample',clock,'BWFXML/BEXT/BWF_TIME_REFERENCE_HIGH+LOW',offset)
            else:
                self.issue('warning','IXML_CLOCK_INVALID','Expected unsigned 32-bit HIGH and LOW words',offset)
        groups = root.findall('TRACK_LIST')
        if len(groups) != 1:
            self.issue('warning','TRACK_LIST',f'Expected one TRACK_LIST, found {len(groups)}',offset)
            return
        tracks = groups[0].findall('TRACK')
        declared = self.xml_value(groups[0], 'TRACK_COUNT', 'track_count', 'BWFXML/TRACK_LIST', offset)
        if declared and as_uint(declared, 65535) != len(tracks):
            self.issue('warning','TRACK_COUNT',f'Declared {declared}, found {len(tracks)} TRACK elements',offset)
        mapped = defaultdict(list)
        for n, track in enumerate(tracks, 1):
            source = f'BWFXML/TRACK_LIST/TRACK[{n}]'
            position = self.xml_value(track,'INTERLEAVE_INDEX','file_channel',source,offset)
            slot = as_uint(position, len(self.channels))
            if not slot:
                self.issue('warning','TRACK_POSITION',f'{source} has unmappable INTERLEAVE_INDEX {position!r}',offset)
            else:
                mapped[slot].append(n)
            for field, tag in [('file_channel','INTERLEAVE_INDEX'),('recorder_input','CHANNEL_INDEX'),('name','NAME'),('function','FUNCTION')]:
                value = position if field == 'file_channel' else self.xml_value(track,tag,field,source,offset,slot or '')
                if value:
                    self.trace(field,value,source+'/'+tag,offset,slot or '')
                    if slot and field != 'file_channel':
                        if field == 'recorder_input' and not as_uint(value,65535):
                            self.issue('warning','TRACK_INPUT',f'{source} has invalid CHANNEL_INDEX {value!r}',offset)
                            continue
                        self.channels[slot-1][field] = value
        for row in self.channels:
            slot = row['file_channel']
            if len(mapped[slot]) > 1:
                self.issue('warning','TRACK_COLLISION',f'TRACKs {mapped[slot]} claim file channel {slot}',offset)
                for field in ('name','recorder_input','function'):
                    row.pop(field,None)
            elif not mapped[slot]:
                self.issue('warning','TRACK_MISSING',f'No TRACK maps to file channel {slot}',offset)
            elif not row.get('name') or not row.get('recorder_input'):
                self.issue('warning','TRACK_DETAIL_MISSING',f'File channel {slot} lacks NAME or CHANNEL_INDEX',offset)

    def scan(self, path):
        with path.open('rb') as stream:
            size = os.fstat(stream.fileno()).st_size
            found = {}
            try:
                for kind, offset, length in chunks(stream,size):
                    if kind not in (b'iXML',b'bext',b'fmt ',b'data'):
                        continue
                    if kind in found:
                        self.issue('error','DUPLICATE_CHUNK',f'Multiple {kind!r} chunks, canonical value withheld',offset-8)
                        found[kind] = None
                    else:
                        found[kind] = (offset,length)
            except InvalidWave as exc:
                self.issue('error','RIFF_STRUCTURE',str(exc))
                for kind, field in ((b'iXML','ixml_state'),(b'bext','bext_state')):
                    if kind not in found:
                        self.row[field] = 'unverified'
            for kind in (b'fmt ', b'data'):
                if kind not in found:
                    self.issue('error','REQUIRED_CHUNK',f'Missing valid {kind!r} chunk')
            if found.get(b'fmt '):
                offset, length = found[b'fmt ']
                stream.seek(offset)
                self.technical(stream.read(min(length,40)),offset,length,found.get(b'data'))
            for kind, field in ((b'bext','bext_state'),(b'iXML','ixml_state')):
                if kind not in found:
                    continue
                if not found[kind]:
                    self.row[field] = 'ambiguous'
                    continue
                offset, length = found[kind]
                stream.seek(offset)
                if kind == b'bext':
                    self.broadcast(stream.read(min(length,602)),length,offset)
                elif length > MAX_XML:
                    self.row[field] = 'oversize'
                    self.issue('warning','IXML_SIZE',f'{length} bytes, XML limit is {MAX_XML}',offset)
                else:
                    self.metadata(stream.read(length),offset)
            if self.row['ixml_state'] == 'absent':
                self.issue('warning','IXML_ABSENT','No readable iXML chunk found')
            elif self.row['ixml_state'] == 'read':
                missing = [key for key in ('scene','take') if not self.row.get(key)]
                if missing:
                    self.issue('warning','SLATE_INCOMPLETE','Missing unambiguous '+', '.join(missing))
            if len(set(self.clocks)) == 1:
                self.row['start_sample'] = self.clocks[0]
            elif self.clocks:
                self.issue('warning','CLOCK_CONFLICT','bext and iXML sample time references disagree')


def as_uint(value, limit):
    if value.isascii() and value.isdecimal():
        digits = value.lstrip('0') or '0'
        if len(digits) <= len(str(limit)) and int(digits) <= limit:
            return int(digits)
    return None


def discover(source):
    if source.is_file():
        if source.suffix.lower() not in ('.wav','.bwf','.wave'):
            raise ValueError('Input file needs a WAV, WAVE or BWF extension')
        return [(source, source.name)]
    if not source.is_dir():
        raise ValueError(f'Input not found: {source}')
    def raise_walk(error):
        raise error
    items = []
    for parent, _, names in os.walk(source, onerror=raise_walk):
        for name in names:
            path = Path(parent) / name
            if path.suffix.lower() in ('.wav','.bwf','.wave') and path.is_file():
                items.append((path,path.relative_to(source).as_posix()))
    return sorted(items,key=lambda pair:pair[1])


def report(source, destination):
    files = discover(source)
    if not files:
        raise ValueError('No WAV, WAVE or BWF files in input')
    if destination.exists() or destination.is_symlink():
        raise ValueError(f'Output already exists: {destination}. Choose a new report directory')
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.take-roll-', dir=destination.parent))
    counts = dict(ok=0, warning=0, error=0)
    try:
        with ExitStack() as opened:
            writers = {}
            for name, columns in TABLES.items():
                stream = opened.enter_context((staging/(name+'.csv')).open('w',encoding='utf-8-sig',newline=''))
                writer = csv.DictWriter(stream,fieldnames=columns.split())
                writer.writeheader()
                writers[name] = writer
            for path, name in files:
                clip = Clip(name)
                try:
                    clip.scan(path)
                except OSError as exc:
                    clip.issue('error','FILE_IO',str(exc))
                counts[clip.row['status']] += 1
                writers['clips'].writerow(clip.row)
                writers['channels'].writerows(clip.channels)
                writers['sources'].writerows(clip.sources)
                writers['diagnostics'].writerows(clip.diagnostics)
        staging.rename(destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    print(f"{destination} | {len(files)} files | {counts['ok']} ok, {counts['warning']} need review, {counts['error']} errors")
    return int(counts['error'] > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__,epilog='Exit: 0 report written, 1 written with file errors, 2 input/output failure.')
    parser.add_argument('source',type=Path,help='WAV file or recursive sound-roll directory')
    parser.add_argument('report',type=Path,help='new output directory')
    args = parser.parse_args()
    try:
        return report(args.source,args.report)
    except (ValueError,OSError) as exc:
        parser.exit(2,f'take-roll: {exc}\n')

if __name__ == '__main__':
    sys.exit(main())

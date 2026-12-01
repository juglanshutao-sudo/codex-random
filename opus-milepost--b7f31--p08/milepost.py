"""Audit complete, sequential Ogg Opus links with a 48 kHz sample clock."""
import argparse
from bisect import bisect_left
import ctypes
import ctypes.util
import json
import struct
import sys
from dataclasses import dataclass
from pathlib import Path


class AuditError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise AuditError(message)


def crc_entry(index):
    value = index << 24
    for _ in range(8):
        value = ((value << 1) ^ (0x04C11DB7 if value & 0x80000000 else 0)) & 0xffffffff
    return value


CRC_TABLE = tuple(map(crc_entry, range(256)))


def checksum(data):
    crc = 0
    for value in data:
        crc = ((crc << 8) & 0xffffffff) ^ CRC_TABLE[(crc >> 24) ^ value]
    return crc


@dataclass
class Page:
    offset: int
    flags: int
    granule: int
    serial: int
    seq: int
    laces: bytes
    body: bytes

    @property
    def end(self):
        return self.offset + 27 + len(self.laces) + len(self.body)


def pages(stream):
    offset = 0
    while header := stream.read(27):
        require(len(header) == 27 and header[:5] == b"OggS\0", f"byte {offset}: invalid Ogg header")
        flags, granule, serial, seq, crc, count = struct.unpack_from("<BqIIIB", header, 5)
        laces = stream.read(count)
        body = stream.read(sum(laces))
        require(len(laces) == count and len(body) == sum(laces), f"byte {offset}: truncated page")
        require(flags <= 7, f"byte {offset}: reserved page flags")
        raw = header[:22] + bytes(4) + header[26:] + laces + body
        require(checksum(raw) == crc, f"byte {offset}: CRC mismatch")
        page = Page(offset, flags, granule, serial, seq, laces, body)
        yield page
        offset = page.end


class PacketClock:
    def __init__(self):
        self.opus = ctypes.CDLL(ctypes.util.find_library("opus") or "libopus.so.0")
        self.opus.opus_packet_parse.argtypes = [
            ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_int16), ctypes.c_void_p,
        ]
        self.opus.opus_packet_get_samples_per_frame.argtypes = [ctypes.c_char_p, ctypes.c_int]
        self.sizes = (ctypes.c_int16 * 48)()

    def duration(self, packet):
        require(packet, "empty Opus audio packet")
        frames = self.opus.opus_packet_parse(packet, len(packet), None, None, self.sizes, None)
        require(frames > 0, "invalid Opus packet framing")
        return frames * self.opus.opus_packet_get_samples_per_frame(packet, 48000)


class SurroundClock:
    """Decode every self-delimited stream in the Ogg packet with libopus."""
    def __init__(self, opus, channels, streams, coupled, mapping):
        self.opus = opus
        ptr = ctypes.c_void_p
        integer = ctypes.c_int
        opus.opus_multistream_decoder_get_size.argtypes = [integer, integer]
        opus.opus_multistream_decoder_init.argtypes = [ptr, integer, integer, integer, integer, ctypes.c_char_p]
        opus.opus_multistream_decode.argtypes = [ptr, ctypes.c_char_p, integer,
                                                ctypes.POINTER(ctypes.c_int16), integer, integer]
        size = opus.opus_multistream_decoder_get_size(streams, coupled)
        require(size > 0, "invalid multistream decoder configuration")
        self.state = ctypes.create_string_buffer(size)
        code = opus.opus_multistream_decoder_init(self.state, 48000, channels, streams, coupled, mapping)
        require(code == 0, f"libopus multistream initialization failed ({code})")
        self.pcm = (ctypes.c_int16 * (5760 * channels))()

    def duration(self, packet):
        require(packet, "empty Opus multistream packet")
        frames = self.opus.opus_multistream_decode(self.state, packet, len(packet), self.pcm, 5760, 0)
        require(frames > 0, f"invalid Opus multistream packet ({frames})")
        return frames


def check_tags(packet):
    require(packet.startswith(b"OpusTags"), "missing OpusTags")
    cursor = 8

    def integer():
        nonlocal cursor
        require(cursor + 4 <= len(packet), "truncated OpusTags length")
        value, = struct.unpack_from("<I", packet, cursor)
        cursor += 4
        return value

    def skip_field():
        nonlocal cursor
        size = integer()
        cursor += size
        require(cursor <= len(packet), "truncated OpusTags field")

    skip_field()
    count = integer()
    require(count <= (len(packet) - cursor) // 4, "truncated OpusTags comments")
    for _ in range(count):
        skip_field()


class Link:
    def __init__(self, page, start_sample, targets):
        self.start_sample = start_sample
        self.targets = targets
        self.matches = {}
        self.packet_start_page = None
        self.serial = page.serial
        self.start = page.offset
        self.seq = 0
        self.stage = "head"
        self.pending = bytearray()
        self.channels = self.skip = self.input_rate = 0
        self.clock = self.mapping = None
        self.origin = self.last = None
        self.coded = self.packets = self.page_count = 0

    def consume(self, page, clock):
        require(page.seq == self.seq, "nonconsecutive page sequence")
        self.seq = (page.seq + 1) & 0xffffffff
        self.page_count += 1
        require(bool(page.flags & 1) == bool(self.pending), "broken packet continuation")
        cursor = finished = duration = 0
        stage_at_start = self.stage
        for lace in page.laces:
            if not self.pending:
                self.packet_start_page = page
            self.pending.extend(page.body[cursor:cursor + lace])
            cursor += lace
            require(len(self.pending) <= 16 * 1024 * 1024, "packet exceeds 16 MiB archive profile")
            if lace == 255:
                continue
            packet = bytes(self.pending)
            self.pending.clear()
            finished += 1
            if self.stage == "head":
                self.read_head(packet, clock)
                self.stage = "tags"
            elif self.stage == "tags":
                check_tags(packet)
                self.stage = "audio"
            else:
                length = self.clock.duration(packet)
                if self.targets:
                    self.locate_packet(page, self.coded + duration, length)
                duration += length
                self.packets += 1
        if stage_at_start != "audio":
            if stage_at_start == "head" or finished:
                require(finished == 1 and not self.pending and page.granule == 0,
                        "header must end alone at page boundary with granule zero")
            else:
                require(page.granule == -1, "unfinished header must have granule -1")
        elif finished:
            self.count_page(page, duration)
        else:
            require(page.granule == -1, "page with no completed packet must have granule -1")
        if page.flags & 4:
            require(not self.pending and stage_at_start == "audio" and finished, "incomplete EOS audio page")

    def read_head(self, packet, clock):
        require(len(packet) >= 19 and packet[:8] == b"OpusHead", "missing OpusHead")
        require(packet[8] == 1, "unsupported OpusHead version")
        self.channels = packet[9]
        self.skip, self.input_rate = struct.unpack_from("<HI", packet, 10)
        family = packet[18]
        if family == 0:
            require(len(packet) == 19 and self.channels in (1, 2), "invalid family-0 OpusHead")
            self.clock = clock
            return
        require(family == 1, "unsupported channel mapping family (expected 0 or 1)")
        require(1 <= self.channels <= 8 and len(packet) == 21 + self.channels, "invalid family-1 OpusHead")
        streams, coupled = packet[19:21]
        mapping = packet[21:]
        require(0 < streams and coupled <= streams and streams + coupled <= 255, "invalid Opus stream counts")
        require(all(out == 255 or out < streams + coupled for out in mapping), "invalid Opus channel map")
        self.clock = SurroundClock(clock.opus, self.channels, streams, coupled, mapping)
        self.mapping = dict(family=family, streams=streams, coupled=coupled, channels=list(mapping))

    def locate_packet(self, page, coded_start, length):
        # The final page may later trim this candidate, or the entire packet.
        first = self.start_sample + coded_start - self.skip
        left = bisect_left(self.targets, max(first, self.start_sample))
        right = bisect_left(self.targets, first + length, lo=left)
        for sample in self.targets[left:right]:
            start_page = self.packet_start_page
            self.matches[sample] = dict(kind="sample", sample=sample,
                link_offset=sample-self.start_sample, packet=self.packets + 1,
                offset_in_packet=sample-first, coded_offset=sample-self.start_sample+self.skip,
                first_page=dict(seq=start_page.seq, byte_start=start_page.offset, byte_end=start_page.end),
                last_page=dict(seq=page.seq, byte_start=page.offset, byte_end=page.end))

    def count_page(self, page, duration):
        granule = page.granule
        require(granule >= 0, "completed audio has negative granule")
        if self.origin is None:
            self.origin = max(0, granule - duration)
            self.last = self.origin
        if page.flags & 4:
            require(self.last <= granule <= self.last + duration, "EOS granule outside final page")
            require(granule - self.origin >= self.skip, "pre-skip exceeds available audio")
        else:
            require(granule == self.last + duration, "audio granule disagrees with decoded packet duration")
        self.coded += duration
        self.last = granule

    def result(self, page, start_sample):
        audible = self.last - self.origin - self.skip
        row = dict(serial=f"{self.serial:08x}", byte_start=self.start, byte_end=page.end,
                    channels=self.channels, input_rate_hint=self.input_rate, pages=self.page_count,
                    packets=self.packets, first_granule_origin=self.origin, final_granule=self.last,
                    packet_samples=self.coded, pre_skip=self.skip,
                    end_trim=self.coded - (self.last - self.origin), playable_samples=audible,
                    start_sample=start_sample, end_sample=start_sample + audible)
        if self.mapping is not None:
            row["channel_mapping"] = self.mapping
        return row


def audit(stream, at=()):
    requested = tuple(at)
    require(all(sample >= 0 for sample in requested), "sample position must be nonnegative")
    targets = sorted(set(requested))
    matches = {}
    clock = PacketClock()
    current = None
    seen = set()
    links = []
    total = 0
    for page in pages(stream):
        try:
            if page.flags & 2:
                require(current is None, "interleaved streams outside sequential-chain profile")
                require(page.serial not in seen, "repeated serial in chain")
                current = Link(page, total, targets)
                seen.add(page.serial)
            require(current is not None and current.serial == page.serial, "page outside active link")
            current.consume(page, clock)
            if page.flags & 4:
                row = current.result(page, total)
                links.append(row)
                total = row["end_sample"]
                for sample, match in current.matches.items():
                    if sample < total:
                        match.update(link=len(links), serial=row["serial"],
                                     granule_index=current.origin + match["coded_offset"])
                        matches[sample] = match
                current = None
        except AuditError as exc:
            raise AuditError(f"byte {page.offset}, serial {page.serial:08x}, page {page.seq}: {exc}") from exc
    require(current is None, "missing EOS at end of file")
    require(links, "no complete Opus links")
    report = dict(schema_version=1, sample_rate=48000, total_samples=total, links=links)
    if requested:
        require(targets[-1] <= total, f"sample position exceeds end ({total})")
        matches[total] = dict(kind="end", sample=total, byte_end=links[-1]["byte_end"])
        report["locations"] = [matches[n] for n in requested]
    return report


def main():
    cli = argparse.ArgumentParser(description="逐链审计 Ogg Opus 的 48 kHz 可播放样本数")
    cli.add_argument("file", type=Path, help="Ogg Opus 文件")
    cli.add_argument("--json", action="store_true", help="输出 JSON 账单")
    cli.add_argument("--at", type=int, action="append", default=[],
                     metavar="SAMPLE", help="反查全局样本位置，可多次使用；总长度表示文件尾")
    args = cli.parse_args()
    try:
        with args.file.open("rb") as stream:
            report = audit(stream, args.at)
    except (OSError, AuditError) as exc:
        print(f"milepost: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("LINK  SERIAL    CH    CODED  -SKIP  -TRIM  =PLAYABLE   TIMELINE [start,end)")
        for number, row in enumerate(report["links"], 1):
            print(f"{number:4}  {row['serial']}  {row['channels']:2}  {row['packet_samples']:7}"
                  f"  {row['pre_skip']:5}  {row['end_trim']:5}  {row['playable_samples']:9}"
                  f"   [{row['start_sample']},{row['end_sample']})")
        print(f"Total {report['total_samples']} samples @ 48000 Hz ({report['total_samples']/48000:.6f} s)")
        for loc in report.get("locations", []):
            if loc["kind"] == "end":
                print(f"@{loc['sample']} EOF byte {loc['byte_end']}")
            else:
                first, last = loc["first_page"], loc["last_page"]
                print(f"@{loc['sample']} link {loc['link']} +{loc['link_offset']},"
                      f" packet {loc['packet']} +{loc['offset_in_packet']},"
                      f" pages {first['seq']}..{last['seq']}, bytes [{first['byte_start']},{last['byte_end']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

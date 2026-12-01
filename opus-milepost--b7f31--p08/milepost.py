"""Audit complete, sequential Ogg Opus links with a 48 kHz sample clock."""
import argparse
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
    def __init__(self, page):
        self.serial = page.serial
        self.start = page.offset
        self.seq = 0
        self.stage = "head"
        self.pending = bytearray()
        self.channels = self.skip = self.input_rate = 0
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
            self.pending.extend(page.body[cursor:cursor + lace])
            cursor += lace
            require(len(self.pending) <= 16 * 1024 * 1024, "packet exceeds 16 MiB archive profile")
            if lace == 255:
                continue
            packet = bytes(self.pending)
            self.pending.clear()
            finished += 1
            if self.stage == "head":
                require(len(packet) >= 19 and packet[:8] == b"OpusHead", "missing OpusHead")
                require(packet[8] == 1, "unsupported OpusHead version")
                require(packet[18] == 0, "unsupported channel mapping family (expected 0)")
                self.channels = packet[9]
                require(len(packet) == 19 and self.channels in (1, 2), "invalid family-0 OpusHead")
                self.skip, self.input_rate = struct.unpack_from("<HI", packet, 10)
                self.stage = "tags"
            elif self.stage == "tags":
                check_tags(packet)
                self.stage = "audio"
            else:
                duration += clock.duration(packet)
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
        return dict(serial=f"{self.serial:08x}", byte_start=self.start, byte_end=page.end,
                    channels=self.channels, input_rate_hint=self.input_rate, pages=self.page_count,
                    packets=self.packets, first_granule_origin=self.origin, final_granule=self.last,
                    packet_samples=self.coded, pre_skip=self.skip,
                    end_trim=self.coded - (self.last - self.origin), playable_samples=audible,
                    start_sample=start_sample, end_sample=start_sample + audible)


def audit(stream):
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
                current = Link(page)
                seen.add(page.serial)
            require(current is not None and current.serial == page.serial, "page outside active link")
            current.consume(page, clock)
            if page.flags & 4:
                row = current.result(page, total)
                links.append(row)
                total = row["end_sample"]
                current = None
        except AuditError as exc:
            raise AuditError(f"byte {page.offset}, serial {page.serial:08x}, page {page.seq}: {exc}") from exc
    require(current is None, "missing EOS at end of file")
    require(links, "no complete Opus links")
    return dict(schema_version=1, sample_rate=48000, total_samples=total, links=links)


def main():
    cli = argparse.ArgumentParser(description="逐链审计 Ogg Opus 的 48 kHz 可播放样本数")
    cli.add_argument("file", type=Path, help="Ogg Opus 文件")
    cli.add_argument("--json", action="store_true", help="输出 JSON 账单")
    args = cli.parse_args()
    try:
        with args.file.open("rb") as stream:
            report = audit(stream)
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
    return 0


if __name__ == "__main__":
    sys.exit(main())

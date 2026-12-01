"""Trace physical segments to observed logical packets."""
from dataclasses import dataclass

from framing import Page, scan


@dataclass
class Track:
    chain: int
    serial: int
    sequence: int | None = None
    granule: int | None = None
    ended: bool = False
    detached_prefix: bool = False
    next_packet: int = 0
    pending: dict | None = None

    def new(self, reasons):
        key = f'{self.chain}/{self.serial}/{self.next_packet}'
        self.next_packet += 1
        self.pending = dict(id=key, chain=self.chain, serial=self.serial,
                            bytes=0, spans=[], reasons=list(reasons),
                            end_page=None, granule=None)

    def finish(self, packets, *, end=None, reason=None):
        if self.pending is None:
            return None
        record, self.pending = self.pending, None
        if reason:
            record['reasons'].append(reason)
        record['end_page'] = end
        record['status'] = 'fragment' if record['reasons'] else 'intact'
        packets.append(record)
        return record


class Inspector:
    def __init__(self):
        self.chain = 0
        self.bos_phase = True
        self.tracks = {}
        self.used_serials = set()
        self.pages = []
        self.packets = []
        self.issues = []

    def issue(self, code, p, **details):
        self.issues.append(dict(code=code, offset=p.start, chain=self.chain,
                                serial=p.serial, sequence=p.sequence, **details))

    def break_pending(self, reason):
        for track in self.tracks.values():
            if track.pending:
                track.detached_prefix = True
                track.finish(self.packets, reason=reason)

    def track_for(self, p):
        bos = bool(p.flags & 2)
        if bos and self.tracks and all(s.ended for s in self.tracks.values()):
            self.chain += 1
            self.tracks = {}
            self.bos_phase = True
        track = self.tracks.get(p.serial)
        if track:
            if track.ended or bos:
                code = 'page_after_eos' if track.ended else 'duplicate_bos'
                self.issue(code, p)
                if track.pending:
                    track.detached_prefix = True
                    track.finish(self.packets, reason=code)
                return None
        else:
            if not bos:
                self.issue('missing_bos', p)
            elif not self.bos_phase:
                self.issue('late_bos', p)
            if p.serial in self.used_serials:
                self.issue('serial_reused', p)
            self.used_serials.add(p.serial)
            track = self.tracks[p.serial] = Track(self.chain, p.serial)
        if not bos:
            self.bos_phase = False
        return track

    def ordered(self, track, p):
        if track.sequence is None:
            if p.flags & 2 and p.sequence != 0:
                self.issue('bos_sequence', p, expected=0)
        else:
            expected = (track.sequence + 1) & 0xffffffff
            distance = (p.sequence - expected) & 0xffffffff
            if distance >= 0x80000000:
                self.issue('sequence_backtrack', p, expected=expected)
                if track.pending:
                    track.detached_prefix = True
                    track.finish(self.packets, reason='sequence_backtrack')
                return False
            if distance:
                track.detached_prefix = False
                self.issue('sequence_gap', p, expected=expected, missing_pages=distance)
                track.finish(self.packets, reason='sequence_gap')
        track.sequence = p.sequence
        return True

    def read_page(self, p):
        track = self.track_for(p)
        row = dict(offset=p.start, end=p.end, body=p.body, chain=self.chain,
                   serial=p.serial, sequence=p.sequence, flags=p.flags,
                   granule_raw=p.granule, crc=f'{p.checksum:08x}', lacing=list(p.laces),
                   last_terminated=None, accepted=False)
        self.pages.append(row)
        if track is None or not self.ordered(track, p):
            return
        row['accepted'] = True
        continued = bool(p.flags & 1)
        reasons = []
        if continued and track.pending is None:
            self.issue('orphan_continuation', p)
            reasons.append('missing_prefix')
        if (track.pending or track.detached_prefix) and not continued:
            self.issue('continuation_required', p)
            track.finish(self.packets, reason='missing_terminator')
            reasons.append('continuation_conflict')
        track.detached_prefix = False
        if p.flags & 2 and (continued or sum(x < 255 for x in p.laces) != 1
                            or not p.laces or p.laces[-1] == 255):
            self.issue('bos_packet_layout', p)
        pos = p.body
        first = 0
        last = None
        for i, size in enumerate(p.laces):
            if track.pending is None:
                track.new(reasons)
                reasons = []
            if size == 255 and i + 1 < len(p.laces):
                continue
            # Coalesce laces belonging to one packet on one physical page.
            width = sum(p.laces[first:i + 1])
            track.pending['spans'].append(dict(page=p.start, sequence=p.sequence,
                                               start=pos, end=pos + width,
                                               lace_first=first, lace_last=i))
            track.pending['bytes'] += width
            pos += width
            first = i + 1
            if size < 255:
                last = track.finish(self.packets, end=p.start)
        nil_eos = bool(p.flags & 4) and not p.laces
        if last:
            row['last_terminated'] = last['id']
            if p.granule == -1:
                self.issue('granule_missing', p)
            else:
                last['granule'] = p.granule
        elif p.granule != -1 and not nil_eos:
            self.issue('granule_without_terminator', p)
        if p.granule != -1 and (last or nil_eos):
            if track.granule is not None and p.granule < track.granule:
                self.issue('granule_regression', p, previous=track.granule)
            track.granule = p.granule
        if p.flags & 4:
            track.ended = True
            if track.pending:
                self.issue('eos_in_packet', p)
                track.finish(self.packets, reason='eos_in_packet')

    def run(self, data, limit):
        for item in scan(data, limit):
            if isinstance(item, Page):
                self.read_page(item)
            else:
                self.issues.append(item)
                self.break_pending('physical_gap')
        for track in self.tracks.values():
            if not track.ended:
                self.issues.append(dict(code='missing_eos', offset=len(data), chain=self.chain,
                                        serial=track.serial))
            if track.pending:
                self.issues.append(dict(code='unfinished_packet', offset=len(data),
                                        chain=self.chain, serial=track.serial))
                track.finish(self.packets, reason='eof_in_packet')
        if not any(p['status'] == 'intact' for p in self.packets):
            self.issues.append(dict(code='no_intact_packets', offset=len(data)))
        return dict(schema=1, input_bytes=len(data), pages=self.pages, packets=self.packets,
                    issues=self.issues)

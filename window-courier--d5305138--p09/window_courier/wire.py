"""Raw wire bytes: explicitly finite epoch/seq, no hidden global index."""
from dataclasses import dataclass
import struct
import zlib
from .config import CourierError

HEADER = struct.Struct("!2sBBIHH")
CRC = struct.Struct("!I")
KIND_TO_ID = {"DATA": 1, "FIN": 2, "ACK": 3}
ID_TO_KIND = {value: key for key, value in KIND_TO_ID.items()}


@dataclass(frozen=True)
class Packet:
    kind: str
    epoch: int
    seq: int
    payload: bytes = b""

    @property
    def address(self):
        return self.epoch, self.seq


def encode(packet):
    if packet.kind not in KIND_TO_ID:
        raise CourierError("unknown packet kind")
    if type(packet.epoch) is not int or not 0 <= packet.epoch < 2**32:
        raise CourierError("wire epoch must be uint32")
    if type(packet.seq) is not int or not 0 <= packet.seq < 2**16:
        raise CourierError("wire seq must be uint16")
    if not isinstance(packet.payload, bytes) or len(packet.payload) > 65535:
        raise CourierError("packet payload must be bytes of length <=65535")
    if (packet.kind == "DATA") != bool(packet.payload):
        raise CourierError("DATA requires nonempty payload; FIN/ACK require empty payload")
    body = HEADER.pack(b"WC", 1, KIND_TO_ID[packet.kind], packet.epoch, packet.seq, len(packet.payload)) + packet.payload
    return body + CRC.pack(zlib.crc32(body))


def decode(raw, config=None):
    if not isinstance(raw, bytes) or len(raw) < HEADER.size + CRC.size:
        raise CourierError("truncated wire packet")
    body, check = raw[:-4], raw[-4:]
    if zlib.crc32(body) != CRC.unpack(check)[0]:
        raise CourierError("CRC32 mismatch")
    magic, version, kind_id, epoch, seq, length = HEADER.unpack(body[:HEADER.size])
    if magic != b"WC" or version != 1 or kind_id not in ID_TO_KIND:
        raise CourierError("unsupported wire header")
    if length != len(body) - HEADER.size:
        raise CourierError("wire payload length mismatch")
    packet = Packet(ID_TO_KIND[kind_id], epoch, seq, body[HEADER.size:])
    if (packet.kind == "DATA") != bool(packet.payload):
        raise CourierError("invalid kind/payload combination")
    if config:
        if seq >= config.space or epoch >= 1 << config.epoch_bits:
            raise CourierError("wire identity exceeds configured finite space")
        if config.identity == "seq-only" and epoch != 0:
            raise CourierError("seq-only packet must have epoch zero")
        if len(packet.payload) > config.chunk_size:
            raise CourierError("wire payload exceeds configured chunk_size")
    return packet


def summary(packet):
    return {"kind": packet.kind, "epoch": packet.epoch, "seq": packet.seq,
            "payload_bytes": len(packet.payload)}

"""Independent endpoints. Receiver receives bytes, never source/channel IDs."""
from base64 import b64encode
from dataclasses import dataclass
from .config import CourierError
from .wire import Packet, decode, encode, summary


@dataclass
class Pending:
    packet: Packet
    attempt: int = 0
    acked: bool = False


class Sender:
    def __init__(self, config, payload, transmit, arm_timer, emit):
        self.cfg = config
        self.total = config.check_payload(payload)
        self.payload = payload
        self.transmit, self.arm_timer, self.emit = transmit, arm_timer, emit
        self.base = self.next_index = 0
        self.pending = {}
        self.finished = False

    def pump(self):
        while self.next_index < min(self.total, self.base + self.cfg.window):
            index = self.next_index
            epoch, seq = self.cfg.address(index)
            if index == self.total - 1:
                packet = Packet("FIN", epoch, seq)
            else:
                start = index * self.cfg.chunk_size
                packet = Packet("DATA", epoch, seq, self.payload[start:start + self.cfg.chunk_size])
            self.pending[index] = Pending(packet)
            self.next_index += 1
            self._send(index)
        self.emit("sender_window", base=self.base, next_index=self.next_index,
                  outstanding=sum(not item.acked for item in self.pending.values()), span=len(self.pending))

    def _send(self, index):
        item = self.pending[index]
        item.attempt += 1
        self.emit("send_data", **summary(item.packet), attempt=item.attempt, retransmission=item.attempt > 1)
        self.transmit(encode(item.packet))
        self.arm_timer(index, item.attempt, self.cfg.timeout)

    def on_timeout(self, index, generation):
        item = self.pending.get(index)
        if item is None or item.acked or item.attempt != generation:
            self.emit("timer_ignored", timer_index=index, generation=generation)
            return
        self.emit("timeout", **summary(item.packet), attempt=item.attempt)
        self._send(index)

    def receive(self, raw):
        try:
            packet = decode(raw, self.cfg)
        except CourierError as exc:
            self.emit("invalid_packet", endpoint="sender", reason=str(exc))
            return
        if packet.kind != "ACK":
            self.emit("invalid_packet", endpoint="sender", reason="expected ACK")
            return
        match = next((index for index, item in self.pending.items() if item.packet.address == packet.address), None)
        if match is None or self.pending[match].acked:
            self.emit("ack_ignored", **summary(packet), reason="not outstanding")
            return
        self.pending[match].acked = True
        self.emit("ack_accept", **summary(packet))
        while self.base in self.pending and self.pending[self.base].acked:
            del self.pending[self.base]
            self.base += 1
        if self.base == self.total:
            self.finished = True
            self.emit("sender_complete")
        else:
            self.pump()


class Receiver:
    def __init__(self, config, transmit, emit):
        self.cfg, self.transmit, self.emit = config, transmit, emit
        self.base_epoch = self.base_seq = 0
        self.buffer = {}
        self.output = bytearray()
        self.closed = False

    def _distance(self, packet):
        if self.cfg.identity == "epoch":
            return (packet.epoch - self.base_epoch) * self.cfg.space + packet.seq - self.base_seq
        return (packet.seq - self.base_seq) % self.cfg.space

    def _previous(self, packet, distance):
        if self.cfg.identity == "epoch":
            return -self.cfg.window <= distance < 0
        return 1 <= (self.base_seq - packet.seq) % self.cfg.space <= self.cfg.window

    def _ack(self, packet):
        ack = Packet("ACK", packet.epoch, packet.seq)
        self.emit("send_ack", **summary(ack))
        self.transmit(encode(ack))

    def _advance(self):
        self.base_seq += 1
        if self.base_seq == self.cfg.space:
            self.base_seq = 0
            if self.cfg.identity == "epoch":
                # A one-past-end local frontier after final FIN is never sent.
                self.base_epoch += 1
            self.emit("receiver_wrap", epoch=self.base_epoch, seq=0)

    def receive(self, raw):
        try:
            packet = decode(raw, self.cfg)
        except CourierError as exc:
            self.emit("invalid_packet", endpoint="receiver", reason=str(exc))
            return
        if packet.kind == "ACK":
            self.emit("invalid_packet", endpoint="receiver", reason="expected DATA or FIN")
            return
        distance = self._distance(packet)
        if self._previous(packet, distance):
            self.emit("duplicate_data", **summary(packet), where="previous window")
            self._ack(packet)
            return
        if self.closed or not 0 <= distance < self.cfg.window:
            self.emit("data_reject", **summary(packet), reason="closed" if self.closed else "outside window")
            return
        if packet.address in self.buffer:
            self.emit("duplicate_data", **summary(packet), where="current buffer")
        else:
            self.buffer[packet.address] = packet
            self.emit("buffer", **summary(packet), out_of_order=distance != 0, buffered=len(self.buffer))
        self._ack(packet)
        while (self.base_epoch, self.base_seq) in self.buffer:
            current = self.buffer.pop((self.base_epoch, self.base_seq))
            if current.kind == "FIN":
                self.closed = True
                self.emit("receiver_complete", **summary(current), bytes=len(self.output))
                self._advance()
                break
            offset = len(self.output)
            self.output.extend(current.payload)
            self.emit("deliver", **summary(current), offset=offset, payload_b64=b64encode(current.payload).decode("ascii"))
            self._advance()
        self.emit("receiver_window", epoch=self.base_epoch, seq=self.base_seq, buffered=len(self.buffer), closed=self.closed)

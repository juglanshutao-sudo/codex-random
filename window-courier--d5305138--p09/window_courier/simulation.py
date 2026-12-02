"""Integer-tick simulation, deterministic ties, full late-packet drain."""
from dataclasses import dataclass
import heapq
from .faults import ChannelPlan
from .protocol import Receiver, Sender
from .wire import summary


@dataclass
class RunResult:
    config: object
    recovered: bytes
    events: list
    decisions: list
    stats: dict


class Simulation:
    def __init__(self, payload, config, script=None, replay=None, selector=None):
        config.check_payload(payload)
        self.cfg = config
        self.payload_bytes = len(payload)
        self.plan = ChannelPlan(config, script, replay, selector)
        self.now = self.serial = self.processed = 0
        self.queue = []
        self.events = []
        self.completion_tick = self.receiver_tick = None
        self.channel_tick = self.peak_queue = 0
        self.receiver = Receiver(config, self.send, self.emit)
        self.sender = Sender(config, payload, self.send, self.arm, self.emit)

    def emit(self, event, **details):
        self.events.append(dict(id=len(self.events), at=self.now, event=event, **details))
        if event == "sender_complete":
            self.completion_tick = self.now
        elif event == "receiver_complete":
            self.receiver_tick = self.now

    def schedule(self, at, priority, kind, value):
        self.serial += 1
        heapq.heappush(self.queue, (at, priority, self.serial, kind, value))
        self.peak_queue = max(self.peak_queue, len(self.queue))

    def arm(self, index, generation, delay):
        self.schedule(self.now + delay, 2, "timer", (index, generation))

    def send(self, raw):
        self.channel_tick = self.now
        packet, plan = self.plan.plan(raw, self.now)
        facts = dict(tx=plan["tx"], **summary(packet))
        self.emit("transmit", **facts, copies=len(plan["copies"]), wire_bytes=len(raw), rule=plan["rule"])
        if not plan["copies"]:
            self.emit("packet_drop", **facts)
        for number, copy in enumerate(plan["copies"]):
            fields = dict(facts, copy=number, delay=copy["delay"], corrupted="flip_byte" in copy)
            if copy["delay"] > self.cfg.lifetime:
                self.schedule(self.now + self.cfg.lifetime, 1, "expire", fields)
                continue
            changed = raw
            if "flip_byte" in copy:
                changed_array = bytearray(raw)
                changed_array[copy["flip_byte"]] ^= 1
                changed = bytes(changed_array)
            self.schedule(self.now + copy["delay"], 0, "arrive", (packet.kind, changed, fields))

    def run(self):
        self.emit("start", identity=self.cfg.identity, seq_bits=self.cfg.seq_bits,
                  epoch_bits=self.cfg.epoch_bits, window=self.cfg.window)
        self.sender.pump()
        termination = "drained"
        while self.queue:
            if self.processed >= self.cfg.max_events:
                termination = "event_limit"
                break
            at, priority, serial, kind, value = heapq.heappop(self.queue)
            if at > self.cfg.max_time:
                termination = "time_limit"
                self.now = self.cfg.max_time
                break
            self.now = at
            self.processed += 1
            if kind == "timer":
                self.sender.on_timeout(*value)
            elif kind == "expire":
                self.channel_tick = self.now
                self.emit("packet_expire", **value)
            else:
                self.channel_tick = self.now
                original_kind, raw, details = value
                self.emit("arrival", **details)
                # Observer IDs never cross endpoint inputs; raw bytes only.
                (self.sender if original_kind == "ACK" else self.receiver).receive(raw)
        self.plan.assert_consumed()
        complete = self.sender.finished and self.receiver.closed
        self.emit("finish", termination=termination, protocol_complete=complete, recovered_bytes=len(self.receiver.output))
        return RunResult(self.cfg, bytes(self.receiver.output), self.events,
                         self.plan.decisions, self._stats(termination, complete))

    def _stats(self, termination, complete):
        rows = self.events
        count = lambda name: sum(row["event"] == name for row in rows)
        txs = [row for row in rows if row["event"] == "transmit"]
        return {
            "termination": termination, "protocol_complete": complete,
            "input_bytes": self.payload_bytes, "recovered_bytes": len(self.receiver.output),
            "completion_tick": self.completion_tick, "receiver_complete_tick": self.receiver_tick,
            "quiescence_tick": self.channel_tick if termination == "drained" else None,
            "last_tick": self.now, "processed_events": self.processed,
            "log_events": len(rows), "peak_event_queue": self.peak_queue,
            "data_transmissions": sum(r["kind"] == "DATA" for r in txs),
            "fin_transmissions": sum(r["kind"] == "FIN" for r in txs),
            "ack_transmissions": sum(r["kind"] == "ACK" for r in txs),
            "wire_bytes_sent": sum(r["wire_bytes"] for r in txs),
            "retransmissions": sum(r["event"] == "send_data" and r["retransmission"] for r in rows),
            "timeouts": count("timeout"), "losses": count("packet_drop"),
            "expired_copies": count("packet_expire"),
            "duplicate_copies": sum(max(0, r["copies"] - 1) for r in txs),
            "invalid_packets": count("invalid_packet"), "duplicate_data": count("duplicate_data"),
            "rejected_data": count("data_reject"), "ignored_acks": count("ack_ignored"),
            "out_of_order": sum(r["event"] == "buffer" and r["out_of_order"] for r in rows),
            "max_receiver_buffer": max((r["buffered"] for r in rows if r["event"] == "buffer"), default=0),
            "delivered_frames": count("deliver"), "sequence_wraps": count("receiver_wrap"),
            "goodput_bytes_per_tick": self.payload_bytes / self.completion_tick if self.completion_tick else 0.0,
        }


def simulate(payload, config, script=None, replay=None, selector=None):
    return Simulation(payload, config, script, replay, selector).run()

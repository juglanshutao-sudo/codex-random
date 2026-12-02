import unittest
from window_courier.config import Config
from window_courier.protocol import Receiver
from window_courier.wire import Packet, encode


class ReceiverBoundaryTests(unittest.TestCase):
    def test_old_epoch_cannot_become_new_payload(self):
        cfg = Config(seq_bits=3, window=4, chunk_size=1)
        events, outgoing = [], []
        receiver = Receiver(cfg, outgoing.append, lambda event, **kw: events.append((event, kw)))
        for seq in range(8):
            receiver.receive(encode(Packet("DATA", 0, seq, bytes([seq]))))
        receiver.receive(encode(Packet("DATA", 0, 0, b"\x00")))
        receiver.receive(encode(Packet("DATA", 1, 0, b"\x08")))
        self.assertEqual(bytes(receiver.output), bytes(range(9)))
        self.assertEqual(sum(k == "deliver" for k, _ in events), 9)


if __name__ == "__main__":
    unittest.main()

"""Regenerate the synthetic mboxrd fixture, byte-for-byte."""
from pathlib import Path


parts = [
    b"From archivist@example.test Fri Jun 14 09:00:00 2024\r\n"
    b"From: Archivist <archivist@example.test>\r\n"
    b"To: reading-room@example.test\r\n"
    b"Subject: Shelf 19 survey\r\nMessage-ID: <survey@shelf.test>\r\n\r\n"
    b">From the east cabinet:\r\n>>From the previous survey\n"
    b">>>From the earlier survey\r\n\r\n",
    b"From lab@example.test Fri Jun 14 10:00:00 2024\n"
    b"From: Lab <lab@example.test>\nSubject: Film sample\n"
    b"Message-ID: <film@shelf.test>\nMIME-Version: 1.0\n"
    b"Content-Type: application/octet-stream\nContent-Transfer-Encoding: base64\n\n"
    b"AAH//g==\n\n",
    b"From curator@example.test Fri Jun 14 11:00:00 2024\n"
    b"From: Curator <curator@example.test>\nSubject: Closing note\n"
    b"Message-ID: <note@shelf.test>\n\n>From now on, keep drawer 19 sealed.",
]


if __name__ == "__main__":
    Path(__file__).with_name("reading-room.mbox").write_bytes(b"".join(parts))

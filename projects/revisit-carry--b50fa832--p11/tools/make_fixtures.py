"""Build small, original record fixtures. No network or external packages."""
import base64
import gzip
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "fixtures"
URL = "https://example.invalid/rain"
DATE = "2025-02-03T12:00:00Z"
IDS = [f"<urn:uuid:00000000-0000-4000-8000-{n:012d}>" for n in range(1, 6)]
BODY = b"Rain log, station 17\n14.2 mm\n"
PROFILE = "http://netpreserve.org/warc/1.1/revisit/identical-payload-digest"


def digest(body):
    return "sha1:" + base64.b32encode(hashlib.sha1(body).digest()).decode()


def record(kind, rid, block, **kwargs):
    fields = {
        "WARC-Type": kind, "WARC-Record-ID": rid, "WARC-Target-URI": URL,
        "WARC-Date": DATE, "Content-Type": "application/http; msgtype=response",
        **kwargs, "Content-Length": str(len(block)),
    }
    header = "\r\n".join(["WARC/1.1", *(f"{k}: {v}" for k, v in fields.items()), "", ""])
    return header.encode() + block + b"\r\n\r\n"


def response(rid=IDS[0], body=BODY, **fields):
    header = b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n"
    return record("response", rid, header + body, **{"WARC-Payload-Digest": digest(body), **fields})


def revisit(rid=IDS[1], **fields):
    return record("revisit", rid, b"HTTP/1.1 200 OK\r\nX-Observation: rain\r\n\r\n",
                  **{"WARC-Date": "2025-02-04T12:00:00Z", "WARC-Payload-Digest": digest(BODY),
                     "WARC-Profile": PROFILE, "WARC-Truncated": "length", **fields})


def gzip_member(raw):
    import io
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buf, mode="wb", mtime=0) as compressed:
        compressed.write(raw)
    return buf.getvalue()


if __name__ == "__main__":
    HERE.mkdir(exist_ok=True)
    (HERE / "a-original.warc").write_bytes(response() + response(IDS[3], b"unrelated"))
    captures = [revisit(**{"WARC-Refers-To": IDS[0]}),
                revisit(IDS[2], **{"WARC-Refers-To": IDS[1], "WARC-Date": "2025-02-05T12:00:00Z"})]
    (HERE / "b-revisits.warc.gz").write_bytes(b"".join(map(gzip_member, captures)))
    (HERE / "seeds.txt").write_text(IDS[2] + "\n")

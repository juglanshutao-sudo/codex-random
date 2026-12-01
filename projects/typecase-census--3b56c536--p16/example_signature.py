"""Sign sample evidence using an ephemeral key held only in process memory."""
from pathlib import Path
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from typecase import canonical


def write_demo(folder):
    report = json.loads((folder / "trap.json").read_bytes())
    key = Ed25519PrivateKey.generate()
    (folder / "trap.ed25519").write_bytes(key.sign(canonical(report)))
    (folder / "demo-public.pem").write_bytes(key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))


if __name__ == "__main__":
    write_demo(Path(__file__).resolve().parent / "examples")

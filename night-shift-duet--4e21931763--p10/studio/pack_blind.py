"""Create a standalone, offline listening form with no work title or answer key."""
import base64
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
audio = (root/'recording/night-shift.mp3').read_bytes()
template = (root/'studio/blind-template.html').read_text()
(root/'K17.html').write_text(template.replace('__AUDIO__',base64.b64encode(audio).decode())
                            .replace('__SHA__',hashlib.sha256(audio).hexdigest()))

"""V0: test byte-level fixity and RFC path escaping with an independent oracle."""
import hashlib
import re
import subprocess

source = b"archive A"
changed = b"archive B"
digest = hashlib.sha512(source).hexdigest()
oracle = subprocess.check_output(["sha512sum"], input=source).split()[0].decode()
assert digest == oracle
assert len(source) == len(changed) and digest != hashlib.sha512(changed).hexdigest()
path = "data/50%0A\n档案"
encoded = path.replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
decoded = re.sub(r"%(25|0A|0D)", lambda m: chr(int(m[1], 16)), encoded)
assert path == decoded
print("sha512sum == hashlib:", digest)
print("same-size change detected:", len(source), "bytes")
print("escaped path:", encoded, "round-trip:", path == decoded)

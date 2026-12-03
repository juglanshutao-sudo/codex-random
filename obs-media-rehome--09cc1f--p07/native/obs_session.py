"""Talk to an isolated, authenticated OBS websocket v5 session for the fixture."""
import base64
import hashlib
import json
import time

from websockets.sync.client import connect


class OBS:
    def __init__(self, port, password):
        for attempt in range(100):
            try:
                self.sock = connect(f"ws://127.0.0.1:{port}", open_timeout=1, close_timeout=2)
                break
            except OSError:
                if attempt == 99:
                    raise
                time.sleep(.15)
        hello = json.loads(self.sock.recv(timeout=15))["d"]
        auth = hello.get("authentication")
        identify = {"rpcVersion": 1, "eventSubscriptions": 0}
        if auth:
            secret = base64.b64encode(hashlib.sha256((password + auth["salt"]).encode()).digest())
            proof = hashlib.sha256(secret + auth["challenge"].encode()).digest()
            identify["authentication"] = base64.b64encode(proof).decode()
        self.sock.send(json.dumps({"op": 1, "d": identify}))
        assert json.loads(self.sock.recv(timeout=10))["op"] == 2
        self.count = 0

    def call(self, method, **params):
        self.count += 1
        self.sock.send(json.dumps({"op": 6, "d": {"requestType": method, "requestId": str(self.count),
                                                   "requestData": params}}))
        result = json.loads(self.sock.recv(timeout=10))["d"]
        if not result["requestStatus"]["result"]:
            raise RuntimeError((method, result["requestStatus"]))
        return result.get("responseData", {})

    def capture(self, name):
        shot = self.call("GetSourceScreenshot", sourceName=name, imageFormat="png",
                         imageWidth=192, imageHeight=108)
        return base64.b64decode(shot["imageData"].split(",", 1)[1])

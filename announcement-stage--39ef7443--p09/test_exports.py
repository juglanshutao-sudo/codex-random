from contextlib import redirect_stdout
from io import StringIO
import json
import unittest
from stage import Stage, main
from test_stage import HERE, read


class ExportChecks(unittest.TestCase):
    def test_default_rejection(self):
        buf = StringIO()
        with redirect_stdout(buf):
            code = main(["run", str(HERE / "examples/curtain-apart.json")])
        self.assertEqual(code, 1)
        reason = buf.getvalue().split("[reply]")[1].split("停演")[0]
        for detail in ("递信人", "隔帘", "可能世界为 灯亮", "亮 都为真"):
            self.assertIn(detail, reason)

    def test_round_trip(self):
        source = read("night-watch")
        stage = Stage(source)
        selected = stage.shortest(1000)
        out = json.loads(json.dumps(stage.rehearse(selected["omitted"])))
        self.assertEqual(out["source"], source)
        self.assertEqual(out["omitted"], selected["omitted"])
        performed = [{"id": l["id"], "round": r["round"], "says": l["says"]}
                     for r in out["rounds"] for l in r["lines"]]
        self.assertEqual(performed, json.loads(json.dumps(selected["selected"])))
        replay = Stage(out["source"]).rehearse(out["omitted"])
        self.assertEqual(out, json.loads(json.dumps(replay)))

if __name__ == "__main__":
    unittest.main()

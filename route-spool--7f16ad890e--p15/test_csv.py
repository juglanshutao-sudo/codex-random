"""Exercise import, solve, reopen and rejected tables via separate processes."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


def cli(*args, expected=0):
    proc = subprocess.run([sys.executable, "-B", "spool.py", *map(str, args)], capture_output=True, text=True)
    assert proc.returncode == expected, (args, proc.stderr, proc.stdout[:150])
    return proc


def main():
    report = {}
    with TemporaryDirectory(dir=".") as temporary:
        root = Path(temporary)
        source, graph, plan = (root / name for name in ("source.csv", "graph.json", "plan.json"))
        depot = '车间, "甲"'
        with source.open("w", newline="", encoding="utf-8-sig") as handle:
            csv.writer(handle).writerows([["v","weight","u","id"], ["二号\n门","7",depot,"005"]])
        cli("import-csv", source, "--start", depot, "-o", graph)
        raw = json.loads(graph.read_text())
        assert raw["edges"] == [{"id":"005","u":depot,"v":"二号\n门","weight":7}]
        cli("solve", graph, "-o", plan)
        report["quoted_unicode_bom_crlf_leading_zeros"] = json.loads(cli("verify", graph, plan).stdout)
        assert report["quoted_unicode_bom_crlf_leading_zeros"]["cost"]["total"] == 14
        previous = graph.read_bytes()
        errors = {}
        invalids = {
            "unsupported_field": "id,u,v,weight,oneway\n1,a,b,1,true\n",
            "duplicate_header": "id,u,u,weight\n1,a,b,2\n",
            "truncated_row": "id,u,v,weight\n1,a,b\n",
            "fractional_weight": "id,u,v,weight\n1,a,b,2.5\n",
            "duplicate_id": "id,u,v,weight\n001,a,b,1\n001,a,b,2\n",
            "unclosed_quote": 'id,u,v,weight\n"unclosed,a,b,2\n',
            "disconnected": "id,u,v,weight\n1,a,b,1\n2,c,d,2\n",
        }
        for name, payload in invalids.items():
            source.write_text(payload)
            rejected = cli("import-csv", source, "--start", "a", "-o", graph, expected=2)
            assert not rejected.stdout and graph.read_bytes() == previous
            errors[name] = rejected.stderr.strip()
        report["protected_output_failures"] = errors

        # Two parallel edges per segment, forming an Eulerian cycle of 5,000
        # vertices. Every edge is needed exactly once so the optimum is known.
        vertices = 5000
        with source.open("w", newline="") as handle:
            table = csv.writer(handle)
            table.writerow(("id","u","v","weight"))
            for index in range(vertices):
                for lane in (1, 2):
                    table.writerow((f"{index}-{lane}", index, (index+1) % vertices, lane))
        durations = {}
        commands = {"import_csv": ("import-csv", source, "--start", "0", "-o", graph),
                    "solve": ("solve", graph, "-o", plan),
                    "verify": ("verify", graph, plan)}
        for name, command in commands.items():
            before = perf_counter()
            outcome = cli(*command)
            durations[name] = round(perf_counter() - before, 4)
        checked = json.loads(outcome.stdout)
        assert checked["edges_covered"] == 10000 and checked["steps"] == 10000
        assert checked["cost"] == {"base":15000, "extra":0, "total":15000}
        report["parallel_cycle"] = {"vertices": vertices, "csv_bytes": source.stat().st_size,
                                    "plan_bytes": plan.stat().st_size, "reopened": checked,
                                    "wall_seconds_including_process_start": durations}
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

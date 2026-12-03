"""Check known all-even chains and a counterexample. Timings exclude puzzle generation."""
import json
from pathlib import Path
from statistics import median
import sys
from time import process_time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT))
from arena import Vertex
from verify import verify


for n in (256, 512, 1024, 2048, 4096):
    graph = {str(i): Vertex(1, 1, (str(i + 1),)) for i in range(n - 1)}
    sink = str(n - 1)
    graph[sink] = Vertex(0, 2, (sink,))
    cert = {"convention":"max-even", "winner":dict.fromkeys(graph, 0), "move":{sink:sink}}
    timings = []
    for _ in range(3):
        start = process_time()
        result = verify(graph, cert)
        timings.append(round((process_time() - start) * 1000, 3))
        assert result == {"valid":True, "even":n, "odd":0, "strategy_edges":1}, result
    pivot = str(n // 2)
    graph[pivot] = Vertex(1, 1, (str(n // 2 + 1), pivot))
    rejection = verify(graph, cert)
    assert rejection["cycle"] == [pivot, pivot] and rejection["peak"] == 1, rejection
    print(json.dumps({"vertices":n, "cpu_ms":timings, "median_ms":median(timings),
                      "clean":result, "modified":rejection}, sort_keys=True), flush=True)

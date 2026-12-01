"""Independent oracle for the published Draposa fixture's explicit column layout."""
import csv
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

archive = Path(__file__).resolve().parents[1] / "examples/plazi-draposa.zip"
with zipfile.ZipFile(archive) as z:
    def keys(name, column):
        with z.open(name) as handle:
            reader = csv.reader(io.TextIOWrapper(handle, encoding="utf8"), delimiter="\t",
                                quoting=csv.QUOTE_NONE)
            next(reader)
            return [row[column] for row in reader]

    parents = Counter(keys("taxa.txt", 0))
    references = keys("occurrences.txt", 1)
    result = {"core_rows": sum(parents.values()), "occurrence_rows": len(references),
              "occurrence_unique_parent": sum(parents[ref] == 1 for ref in references),
              "occurrence_unresolved": sum(parents[ref] != 1 for ref in references)}
    print(json.dumps(result, indent=2))

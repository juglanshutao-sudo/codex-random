"""Optional comparison with the diff-cover 9.7.1 patch parser."""
from pathlib import Path

from diff_cover.diff_reporter import GitDiffReporter

project = Path(__file__).resolve().parents[1]
sample = (project / "sample" / "change.patch").read_text()
added = GitDiffReporter()._parse_diff_str(sample)
actual = {file: lines for file, (lines, _) in added.items()}
expected = {"severity.py": [5, 6, 7, 8, 16], "retry_window.py": [1, 2]}
assert actual == expected, actual
print(actual)

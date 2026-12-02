"""Check representation assumptions with the installed Pandoc executable."""
import json
import subprocess

def pandoc(args, content):
    return subprocess.run(["pandoc", *args], input=content, text=True, capture_output=True)

def ids(node):
    if isinstance(node, dict):
        if node.get("t") == "Cite":
            yield [item["citationId"] for item in node["c"][0]]
        for value in node.values():
            yield from ids(value)
    if isinstance(node, list):
        for value in node:
            yield from ids(value)

sample = "---\nnocite: |\n  @*, @supplement\n---\n\nStudy [@paper; @other]. Same @paper. Literal `@ignore`.\n"
document = json.loads(pandoc(["-f", "markdown+citations", "-t", "json"], sample).stdout)
print(pandoc(["--version"], "").stdout.splitlines()[0], document["pandoc-api-version"])
print("nocite", list(ids(document["meta"]["nocite"])))
print("body", list(ids(document["blocks"])))
for key in [42, 42.0, 4.2]:
    result = pandoc(["-f", "csljson", "-t", "csljson"], json.dumps([{"id": key, "type": "book", "title": "Foo"}]))
    print("csl id", repr(key), "exit", result.returncode,
          "result", repr(json.loads(result.stdout)[0]["id"]) if result.returncode == 0 else result.stderr.strip())

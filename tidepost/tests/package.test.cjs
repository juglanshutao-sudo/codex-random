const test = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");

const root = join(__dirname, "..");
const read = name => readFileSync(join(root, name), "utf8");
const template = read("ui.html");

test("controls and SVG symbols have unique document IDs", () => {
  const ids = [...template.matchAll(/\sid="([^"]+)"/g)].map(match => match[1]);
  const duplicates = ids.filter((value, index) => ids.indexOf(value) !== index);
  assert.deepEqual(duplicates, []);
});

test("offline edition embeds exactly the current sources", () => {
  const expected = template
    .replace('  <link rel="stylesheet" href="./style.css">', () => "<style>\n" + read("style.css") + "\n</style>")
    .replace(/<script src="\.\/([\w.-]+)"><\/script>/g, (_, name) => "<script>\n" + read(name) + "\n</script>");
  assert.equal(read("index.html") === expected, true, "Rebuild index.html with python build.py");
});

import { readFile, writeFile } from "node:fs/promises";

const localFile = name => new URL(name, import.meta.url);
const template = await readFile(localFile("page.html"), "utf8");
const style = await readFile(localFile("style.css"), "utf8");
const sources = ["physics.js", "journal.js", "chart.js", "app.js"];
const scripts = await Promise.all(sources.map(name => readFile(localFile(name), "utf8")));

if (!template.includes("<!-- STYLE -->") || !template.includes("<!-- SCRIPTS -->")) {
  throw new Error("模板缺少内联资源的位置");
}

const html = template
  .replace("<!-- STYLE -->", () => "<style>\n" + style + "\n</style>")
  .replace("<!-- SCRIPTS -->", () => scripts.map(code => "<script>\n" + code.replace(/<\/script/gi, "<\\/script") + "\n</script>").join("\n"));
await writeFile(localFile("index.html"), html);
console.log("index.html · " + Buffer.byteLength(html) + " bytes");

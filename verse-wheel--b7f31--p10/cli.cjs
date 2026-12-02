#!/usr/bin/env node
"use strict";
const wheel = require("./wheel");
require("./score");
const help = `停渡簿 · 原创散文六章
node cli.cjs [--seed 种子] [--motif button|letter|bell] [--act keep|cross] [--format text|json]
node cli.cjs --bookmark 'v=1&seed=芦花白&motif=button&act=cross'
使用浏览器打开 index.html 可阅读、选择去向与打印。`;
function cli(args) {
  if (args.includes("--help")) return help;
  const values = {}, options = ["seed", "motif", "act", "format", "bookmark"];
  for (let i = 0; i < args.length; i += 2) {
    const key = args[i].slice(2);
    if (!args[i].startsWith("--") || !options.includes(key) || i + 1 >= args.length) throw Error(help);
    if (Object.hasOwn(values, key)) throw Error("重复选项 " + key);
    values[key] = args[i+1];
  }
  const {format="text", bookmark, ...spec} = values;
  if (!["json","text"].includes(format)) throw Error("输出格式应为 text 或 json。");
  if (bookmark !== undefined && Object.keys(spec).length) throw Error("书签已包含种子、物件和去向。");
  const r = wheel.compose(bookmark === undefined ? spec : wheel.parseBookmark(bookmark));
  if (format === "json") return JSON.stringify(r,null,2);
  return ["停渡簿 · " + r.title, ...r.passages.map((p,i)=>(i+1)+"  "+p.heading+"\n"+p.text),
    "重读书签  "+wheel.bookmark(r.spec)].join("\n\n");
}
try { console.log(cli(process.argv.slice(2))); }
catch(error){ console.error(error.message); process.exitCode=2; }

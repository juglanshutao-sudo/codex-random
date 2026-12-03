#!/usr/bin/env node
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const {plan, formatReport} = require("./core.cjs");

const HELP = [
  "补纸槽的浆量单  |  Leafcast Dose",
  "node leafcast.cjs inspect JOB.json [--format sheet|json|csv|svg] [--out FILE]",
  "node leafcast.cjs issue JOB.json --by NAME [--format sheet|json|csv|svg] [--out FILE]",
  "inspect  检查物理框、标尺、逐叶缺损及同槽条件，默认为屏幕用量单。",
  "issue    核对各叶复核信息与同槽摆位，生成署名估算单。",
  "未指定 --out 时写到标准输出。已有文件会保留，请为本次签单选新文件名。"
].join("\n");
function parse(argv) {
  const [command, job, ...args] = argv;
  if (!["inspect","issue"].includes(command) || !job || job.startsWith("--")) throw Error(HELP);
  const options = new Map();
  for (let i=0; i<args.length; i+=2) {
    const key = args[i], value = args[i+1];
    if (!["--format","--out","--by"].includes(key) || options.has(key) || !value || value.startsWith("--"))
      throw Error("选项缺失或重复："+key+"\n"+HELP);
    options.set(key,value);
  }
  const by = options.get("--by");
  if ((command === "issue") !== (by !== undefined)) throw Error("issue 需要 --by NAME；inspect 用于草稿。");
  const format = options.get("--format") || "sheet";
  if (!["sheet","json","csv","svg"].includes(format)) throw Error("--format 请选择 sheet、json、csv 或 svg。");
  return {job,by,format,out:options.get("--out")};
}
function readFile(source, limit) {
  const st = fs.statSync(source);
  if (!st.isFile() || st.size > limit) throw Error(source+" — 请选择尺寸范围内的普通文件。");
  const bytes = fs.readFileSync(source);
  return {text:bytes.toString("utf8"),sha256:crypto.createHash("sha256").update(bytes).digest("hex")};
}
function loadReport(opts) {
  const file = fs.realpathSync(opts.job), base = path.dirname(file);
  const source = readFile(file, 8*1024*1024);
  let job;
  try { job = JSON.parse(source.text); }
  catch (err) { throw Error(opts.job+" — JSON 格式有误；请检查引号、逗号与编码。\n"+err.message); }
  const source_sha256 = [{name:path.basename(file),sha256:source.sha256}];
  const masks = new Map();
  function readMask(name) {
    if (path.isAbsolute(name)) throw Error(name+" — 掩模请使用工单目录内的相对路径。");
    const location = fs.realpathSync(path.resolve(base,name));
    const relative = path.relative(base,location);
    if (relative === ".." || relative.startsWith(".."+path.sep) || path.isAbsolute(relative))
      throw Error(name+" — 请将掩模放回工单所在目录或其子目录。");
    const mask = readFile(location,128*1024*1024);
    if (masks.has(name) && masks.get(name) !== mask.sha256) throw Error(name+" — 掩模在运行中变更；请核对输入并重试。");
    if (!masks.has(name)) source_sha256.push({name,sha256:mask.sha256});
    masks.set(name,mask.sha256);
    return mask.text;
  }
  return {...plan(job,readMask,opts.by),source_sha256};
}
// Publish a completed, closed file under a fresh name. A concurrent issue cannot overwrite it.
function saveNew(destination, text) {
  const file = path.resolve(destination);
  const tmp = path.join(path.dirname(file),".leafcast-"+crypto.randomUUID()+".tmp");
  const fd = fs.openSync(tmp,"wx",0o600);
  try {
    try { fs.writeFileSync(fd,text,"utf8"); fs.fsyncSync(fd); }
    finally { fs.closeSync(fd); }
    fs.linkSync(tmp,file);
  } finally { fs.unlinkSync(tmp); }
}
function main(args) {
  if (args.length === 0 || (args.length === 1 && ["-h","--help"].includes(args[0]))) {
    process.stdout.write(HELP+"\n"); return;
  }
  const opts = parse(args);
  const report = formatReport(loadReport(opts),opts.format);
  if (opts.out) { saveNew(opts.out,report); process.stderr.write("已保存 "+opts.out+"\n"); }
  else process.stdout.write(report);
}
try { main(process.argv.slice(2)); }
catch (err) {
  const hint = err.code === "EEXIST" ? "输出已存在。请选新文件名后重试。" :
    err.code === "ENOENT" ? "请检查输入路径、掩模相对路径和输出父目录。" : "";
  process.stderr.write("工单未生成  "+err.message+"\n"+(hint?hint+"\n":""));
  process.exitCode = 2;
}

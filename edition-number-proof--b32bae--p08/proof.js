"use strict";

const fields = ["sku","title","binding","registered_isbn","cover_isbn","scan_ean","price_addon"];
const labels = {registered_isbn:"登记书号",cover_isbn:"封底展示",scan_ean:"扫描主码",price_addon:"价格附加码"};
const numberFields = ["registered_isbn","cover_isbn","scan_ean"];

function parseSnapshot(text) {
  // The agency's own XML includes an internal DTD with element declarations.
  if (/<!ENTITY\b|<!DOCTYPE[^[]*(?:SYSTEM|PUBLIC)\s+["']/i.test(text)) throw Error("XML 含外部资源或实体声明，请使用机构原始文件。");
  const doc = new DOMParser().parseFromString(text, "application/xml");
  if (doc.querySelector("parsererror") || doc.documentElement.localName !== "ISBNRangeMessage") throw Error("无法读取 ISBNRangeMessage XML。");
  const root = doc.documentElement;
  function child(node, name) {
    const match = [...node.children].filter(c => c.tagName === name);
    if (match.length !== 1) throw Error("XML 必须有且只有一个 " + name + "。");
    return match[0];
  }
  function value(node,name) {
    const v = child(node,name).textContent.trim();
    if (!v) throw Error("XML 的 " + name + " 为空。");
    return v;
  }
  function table(container, name, prefixFormat) {
    const map = Object.create(null);
    for (const entry of child(root,container).children) {
      if (entry.tagName !== name) throw Error("无法识别的规则节点 " + entry.tagName);
      const prefix = value(entry,"Prefix");
      if (!prefixFormat.test(prefix) || map[prefix]) throw Error("XML 前缀无效或重复：" + prefix);
      map[prefix] = [...child(entry,"Rules").children].map(node => {
        if (node.tagName !== "Rule") throw Error("Rules 含无法识别的节点。");
        const interval = value(node,"Range");
        const length = value(node,"Length");
        if (!/^[0-9]{7}-[0-9]{7}$/.test(interval) || !/^[0-7]$/.test(length)) throw Error("范围或长度无效：" + interval);
        const [lo,hi] = interval.split("-");
        if (lo > hi) throw Error("范围的下限超过上限：" + interval);
        return {lo,hi,length:Number(length)};
      }).sort((a,b) => a.lo.localeCompare(b.lo));
      if (map[prefix].some((r,i,arr) => i && r.lo <= arr[i-1].hi)) throw Error("XML 存在相交范围：" + prefix);
    }
    if (!Object.keys(map).length) throw Error(container + " 缺少记录。");
    return map;
  }
  return {source:value(root,"MessageSource"), serial:value(root,"MessageSerialNumber"), date:value(root,"MessageDate"),
    ean:table("EAN.UCCPrefixes","EAN.UCC",/^(978|979)$/), groups:table("RegistrationGroups","Group",/^(978|979)-[0-9]{1,7}$/)};
}

function parseManifest(text) {
  text = text.replace(/^\uFEFF/,"");
  const records = [];
  let cells = [], field = "", state = "plain";
  function finishRow() {
    cells.push(field);
    if (cells.length > 1 || cells[0].trim()) records.push(cells);
    cells = []; field = ""; state = "plain";
  }
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (state === "quoted") {
      if (c === '"' && text[i+1] === '"') { field += '"'; i++; }
      else if (c === '"') state = "closed";
      else field += c;
    } else if (c === ",") {
      cells.push(field); field = ""; state = "plain";
    } else if (c === "\r" || c === "\n") {
      if (c === "\r" && text[i+1] === "\n") i++;
      finishRow();
    } else if (c === '"' && !field && state === "plain") state = "quoted";
    else if (state === "closed" || c === '"') throw Error("CSV 引号错误，请在表格软件中重新导出。");
    else field += c;
  }
  if (state === "quoted") throw Error("CSV 引号尚未闭合。");
  finishRow();
  const header = (records.shift() || []).map(s => s.trim());
  if (new Set(header).size !== header.length) throw Error("CSV 有重复的列名。");
  const missing = fields.slice(0,6).filter(k => !header.includes(k));
  if (missing.length) throw Error("CSV 缺少列：" + missing.join("、"));
  if (!records.length) throw Error("清单没有版次记录。");
  const ids = new Set();
  return records.map((cells,i) => {
    if (cells.length !== header.length) throw Error("第 " + (i+2) + " 条 CSV 记录列数不一致。");
    const raw = Object.fromEntries(fields.map(k => [k,cells[header.indexOf(k)] ?? ""]));
    const row = {...raw,raw,sku:raw.sku.trim(),title:raw.title.trim(),binding:raw.binding.trim()};
    if (!row.sku || !row.title || !row.binding) throw Error("第 " + (i+2) + " 条记录缺少 SKU、书名或装帧。");
    if (ids.has(row.sku)) throw Error("SKU 重复：" + row.sku);
    ids.add(row.sku);
    return row;
  });
}

const reasons = {missing:"缺失", checksum:"校验位错误", prefix:"不是书号前缀", format:"格式错误"};
function reconcile(manifest, snapshot) {
  const owners = new Map();
  for (const row of manifest) {
    const {isbn13} = identify(row.registered_isbn);
    if (isbn13) owners.set(isbn13, [...(owners.get(isbn13)||[]), row.sku]);
  }
  return manifest.map(row => {
    const numbers = {}, issues = [];
    function issue(code, field, message, matches = []) {
      issues.push({code,field,expected_sku:row.sku,matched_skus:matches,message});
    }
    for (const field of numberFields) {
      const number = identify(row[field], field === "scan_ean");
      numbers[field] = number;
      if (number.error) {
        issue(number.error,field,labels[field] + reasons[number.error]);
        continue;
      }
      number.range = segment(number.isbn13,snapshot);
      number.matched_skus = owners.get(number.isbn13) || [];
      if (field === "registered_isbn" && number.matched_skus.length > 1)
        issue("duplicate_registration",field,"同一书号登记在多个 SKU，须先核实登记簿。",number.matched_skus);
      if (field !== "registered_isbn" && !numbers.registered_isbn.isbn13)
        issue("expected_unverified",field,labels[field] + "校验位正确，当前 SKU 缺少有效登记号，无法确认归属。",number.matched_skus);
      if (field !== "registered_isbn" && number.isbn13 === numbers.registered_isbn.isbn13 && number.matched_skus.length > 1)
        issue("ambiguous_owner",field,labels[field] + "匹配多个登记 SKU，归属待核。",number.matched_skus);
      if (field !== "registered_isbn" && numbers.registered_isbn.isbn13 && number.isbn13 !== numbers.registered_isbn.isbn13) {
        const matches = number.matched_skus;
        issue(matches.length > 1 ? "ambiguous_owner" : matches.length ? "other_sku" : "unknown_owner",
          field, matches.length ? labels[field] + "对应 " + matches.join("、") : labels[field] + "与登记不同，本清单未找到归属。", matches);
      }
      if (number.range.status !== "confirmed")
        issue(number.range.status,field,labels[field] + "校验位正确，" + (number.range.status === "group_unconfirmed" ? "注册组" : "出版者号段") + "未获确认。");
      if (field === "cover_isbn" && number.sourceLength === 10)
        issue("legacy_display",field,"封底为旧式十位书号，请核对本次印制的十三位展示号。");
      if (field === "cover_isbn" && number.sourceLength === 13 && number.range.parts) {
        const printed = row[field].trim().replace(/^ISBN(?:-13)?\s*[:：]?\s*/i,"").trim().replace(/[‐‑]/g,"-");
        if (printed.includes("-") && printed.replace(/\s+/g,"") !== number.range.parts.join("-"))
          issue("display_hyphens",field,"封底连字符与快照分段不同。");
      }
    }
    if (row.price_addon.trim() && !/^[0-9]{5}$/.test(row.price_addon.trim()))
      issue("addon_format","price_addon","价格附加码应独立填写五位数字。");
    return {...row, numbers, issues};
  });
}

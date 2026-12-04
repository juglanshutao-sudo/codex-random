import assert from "node:assert/strict";
import http from "node:http";
import { readFile, stat } from "node:fs/promises";
import { resolve, sep, extname } from "node:path";
import { chromium } from "playwright";

const [bellBase, bellCandidate, emberBase, emberCandidate] = process.argv.slice(2);
if (process.argv.length !== 6) {
  throw Error("Usage: node verify.mjs BELL_BASE BELL_CANDIDATE EMBER_BASE EMBER_CANDIDATE");
}
const roots = new Map([
  ["bell-base", bellBase], ["bell-candidate", bellCandidate],
  ["ember-base", emberBase], ["ember-candidate", emberCandidate],
].map(([key, path]) => [key, resolve(path)]));
for (const [key, path] of roots) {
  assert((await stat(resolve(path, "index.html"))).isFile(), key + " index.html");
}
const types = {".html":"text/html", ".css":"text/css", ".js":"text/javascript", ".mjs":"text/javascript", ".svg":"image/svg+xml", ".json":"application/json"};
const server = http.createServer(async (req, res) => {
  try {
    const [, name, ...parts] = new URL(req.url, "http://localhost").pathname.split("/");
    const root = roots.get(name);
    if (!root) throw Error("Unknown directory");
    const file = resolve(root, decodeURIComponent(parts.join("/")) || "index.html");
    if (!file.startsWith(root + sep)) throw Error("Path escapes directory");
    res.writeHead(200, {"Content-Type":types[extname(file)] || "application/octet-stream","Cache-Control":"no-store"});
    res.end(await readFile(file));
  } catch {
    if (!res.headersSent) res.writeHead(404);
    res.end();
  }
});
await new Promise((accept, reject) => {
  server.once("error", reject);
  server.listen(0, "127.0.0.1", accept);
});
const origin = "http://127.0.0.1:" + server.address().port;
const pathAlder = ["B5","C3",null,null];
const bellWin = [0,-1,-1,1,-1,-1];
const bellKey = "bell-orchard.v1", emberKey = "emberline.reserve.v1";

async function fresh(context, name, ready, errors) {
  const page = await context.newPage();
  page.on("pageerror", error => errors.push(String(error)));
  await page.goto(origin + "/" + name + "/", {waitUntil:"load"});
  await page.locator(ready).first().waitFor({state:"visible"});
  return page;
}
const bytes = (p, key) => p.evaluate(k => localStorage.getItem(k), key);
const disk = async (p, key) => JSON.parse(await bytes(p, key));
const chooseBell = (p,n) => p.keyboard.press(String(n));
const bellSlot = (p,t) => p.locator('.slot[data-t="' + t + '"]');
const emberSlot = (p,square) => p.locator('[data-square="' + square + '"]');
const click = (p, selector) => p.locator(selector).click();
async function bellSolve(p) {
  await click(p, '.slot[data-t="0"]');
  await chooseBell(p,2);
  await click(p, '.slot[data-t="3"]');
  await click(p, "#continue .next");
}
async function openWild(p, seed) {
  await click(p, "#groves");
  await p.locator("#seed").fill(String(seed));
  await click(p, '#wild-form button[type="submit"]');
  assert.match(await p.locator("#chapter").innerText(), new RegExp(String(seed).padStart(6,"0")));
}
async function emberWin(p) {
  for (const step of pathAlder) {
    if (step) await emberSlot(p,step).click();
    await click(p,"#advance");
  }
  assert.equal(await p.locator("#campaign").innerText(),"1 / 3 reserves held");
}
async function openPatrol(p, index) {
  await click(p,"#journal");
  await click(p,'[data-open="'+index+'"]');
}
async function scope(browser, name, ready, test) {
  const context = await browser.newContext({viewport: {width: 1280, height: 950}});
  const errors = [];
  try {
    await test(context, () => fresh(context, name, ready, errors));
    assert.deepEqual(errors, [], name + " uncaught page errors");
  } finally { await context.close(); }
}
async function bellMain(browser,name,expectFixed) {
  await scope(browser,name,'.slot[data-t="0"]',async (context, open) => {
    const a=await open(), b=await open();
    assert.match(await a.locator("#chapter").innerText(),/01 \/ 06/);
    assert.match(await b.locator("#chapter").innerText(),/01 \/ 06/);
    await bellSolve(a);
    assert.deepEqual((await disk(a,bellKey)).wins[0],bellWin);
    assert.equal((await disk(a,bellKey)).level,1);
    await chooseBell(b,3);
    const c=await open();
    const current=await disk(c,bellKey);
    assert.match(await c.locator("#chapter").innerText(),expectFixed?/02 \/ 06/:/01 \/ 06/);
    assert.equal(current.level,expectFixed?1:0);
    assert.deepEqual(current.wins[0],expectFixed?bellWin:undefined);
    assert.equal(current.selected,2);
    if (expectFixed) {
      const before=await bytes(c,bellKey);
      await c.reload({waitUntil:"load"});
      assert.match(await c.locator("#chapter").innerText(),/02 \/ 06/);
      assert.equal(await bytes(c,bellKey),before);
    }
  });
  console.log(expectFixed?"BELL GREEN: stale tab can change only selected bell; fresh browser retains Grove02 and win":"BELL RED: shipped stale key 3 loses newer Grove02 and win");
}
async function bellControls(browser) {
  await scope(browser,"bell-candidate",'.slot[data-t="0"]',async (_, open) => {
    const a=await open(), b=await open();
    await openWild(a,412);
    await bellSlot(a,0).click();
    const seed412=(await disk(a,bellKey)).wildDrafts[412];
    await bellSlot(b,0).click();
    let current=await disk(b,bellKey);
    assert.equal(current.mode,"wild");
    assert.equal(current.drafts[0][0],0);
    assert.deepEqual(current.wildDrafts[412],seed412);
    await openWild(b,413);
    await bellSlot(b,0).click();
    const seed413=(await disk(b,bellKey)).wildDrafts[413];
    await bellSlot(a,3).click();
    current=await disk(a,bellKey);
    assert.equal(current.wild.seed,413);
    assert.equal(current.wildDrafts[412][3],0);
    assert.deepEqual(current.wildDrafts[413],seed413);
    const c=await open();
    assert.match(await c.locator("#chapter").innerText(),/000413/);
    await openWild(c,412);
    assert.equal(await bellSlot(c,3).getAttribute("data-bell"),"0");
    await bellSlot(c,3).click();
    assert.equal((await disk(c,bellKey)).wildDrafts[412][3],-1);
    await c.keyboard.press("u");
    assert.equal((await disk(c,bellKey)).wildDrafts[412][3],0);
    assert.deepEqual((await disk(c,bellKey)).wildDrafts[413],seed413);
    // Obtain the stock seed solver over this page's same origin; drive its
    // sequence through real UI events rather than directly mutating storage.
    const pattern=await c.evaluate(async () => {
      const {wildGrove}=await import("./wild.mjs");
      const {solutions}=await import("./engine.mjs");
      return solutions(wildGrove(412).target)[0];
    });
    for (const [t,next] of (await disk(c,bellKey)).wildDrafts[412].entries()) {
      if (next!==-1) { await chooseBell(c,next+1);await bellSlot(c,t).click(); }
    }
    for (const [t,next] of pattern.entries()) {
      if (next!==-1) { await chooseBell(c,next+1);await bellSlot(c,t).click(); }
    }
    await click(c,"#continue .next");
    current=await disk(c,bellKey);
    assert.equal(current.wildDrafts[412],undefined);
    assert.deepEqual(current.wild.slots,Array(pattern.length).fill(-1));
    assert.deepEqual(current.wildDrafts[413],seed413);
    assert.equal(current.drafts[0][0],0);
    await openWild(c,413);
    await openWild(a,412);
    assert.deepEqual((await disk(a,bellKey)).wild.slots,Array(pattern.length).fill(-1));
  });
  console.log("BELL GREEN: campaign/Wild coexist, isolated seed writes, undo, explicit reset and no stale resurrection");
}
async function emberMain(browser,name,expectFixed,staleFirst) {
  await scope(browser,name,"#campaign",async (_, open) => {
    const first=await open(), second=await open();
    const [a,b]=staleFirst?[second,first]:[first,second];
    await emberWin(a);
    assert.deepEqual((await disk(a,emberKey)).best.alder,pathAlder);
    await openPatrol(b,0);
    const c=await open();
    const current=await disk(c,emberKey);
    assert.equal(await c.locator("#campaign").innerText(),(expectFixed?"1":"0")+" / 3 reserves held");
    for (const k of ["best","last","runs"])assert.deepEqual(current[k].alder,expectFixed?pathAlder:undefined);
  });
  console.log((expectFixed?"EMBERLINE GREEN: preserves best, last, and active run on stale Open Patrol": "EMBERLINE RED: shipped stale Open Patrol wipes all prior medals and runs") + (staleFirst?" (reversed creation order)":""));
}
async function emberControls(browser) {
  await scope(browser,"ember-candidate","#campaign",async (_,open) => {
    const a=await open();
    await emberWin(a);
    const initial=await bytes(a,emberKey);
    await click(a,"#watch");
    await click(a,"#beginTrial");
    await click(a,"#advance");
    await click(a,"#endTrial");
    await click(a,"#exitReplay");
    assert.equal(await bytes(a,emberKey),initial,"trial does not mutate save bytes");
    const b=await open();
    await click(a,"#journal");
    await click(a,"#reset");
    await click(a,"#confirm");
    assert.deepEqual((await disk(a,emberKey)).runs.alder,[]);
    await emberSlot(a,"B5").click();
    await click(a,"#advance");
    await openPatrol(b,1);
    await click(b,"#advance");
    const current=await disk(b,emberKey);
    assert.equal(current.active,1);
    assert.deepEqual(current.runs.alder,["B5"]);
    assert.deepEqual(current.runs.juniper,[null]);
    assert.deepEqual(current.best.alder,pathAlder);
    assert.deepEqual(current.last.alder,pathAlder);
    const c=await open();
    await c.reload({waitUntil:"load"});
    assert.equal(await c.locator("#campaign").innerText(),"1 / 3 reserves held");
    assert.deepEqual(await disk(c,emberKey),current);
  });
  console.log("EMBERLINE GREEN: trial bytes unchanged, intentional restart/save, other reserve and reload preserve records");
}
let browser;
try {
  browser = await chromium.launch({headless:true});
  console.log("Chromium", browser.version());
  await bellMain(browser,"bell-base",false);
  await bellMain(browser,"bell-candidate",true);
  await bellControls(browser);
  for (const reversed of [false,true]) {
    await emberMain(browser,"ember-base",false,reversed);
    await emberMain(browser,"ember-candidate",true,reversed);
  }
  await emberControls(browser);
  console.log("PASS: both defects reproduced on shipped copies, and both candidates passed Chromium controls.");
} finally {
  try { await browser?.close(); } finally { await new Promise(accept=>server.close(accept)); }
}

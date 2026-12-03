"use strict";
const {mapLeaf,inspectLayout,describeIssue}=require("./layout.cjs");

function fail(at, advice) { throw new Error(at + " — " + advice); }
function fields(value, at, allowed) {
  if (!value || typeof value !== "object" || Array.isArray(value)) fail(at, "需要对象。");
  for (const name of Object.keys(value)) if (!allowed.includes(name))
    fail(at + "." + name, "未知字段；请核对字段拼写和单位。");
}
function label(value, at) {
  if (typeof value !== "string" || !value.trim() || /[\u0000-\u001f\u007f]/.test(value))
    fail(at, "填写单行非空文字。");
  return value.trim();
}
function positive(value, at) {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0)
    fail(at, "需要有限正数；核对单位、小数点和测量有效位数。");
  return value;
}
function whole(value, at, minimum) {
  if (!Number.isSafeInteger(value) || value < minimum) fail(at, "像素坐标／数量须为有效整数。");
  return value;
}
function profileMatch(item, at, expected) {
  if (item.profile !== expected) fail(at + ".profile", "请核对浆料批号、添加物及压干条件；不同条件须另开槽单。");
}
function calibration(frame) {
  fields(frame, "frame", ["x","y","w","h","width_cm","height_cm","check_x","check_y"]);
  whole(frame.x, "frame.x", 0); whole(frame.y, "frame.y", 0);
  whole(frame.w, "frame.w", 1); whole(frame.h, "frame.h", 1);
  const xScale = positive(frame.width_cm, "frame.width_cm") / frame.w;
  const yScale = positive(frame.height_cm, "frame.height_cm") / frame.h;
  function ruler(record, scale, axis) {
    const at = "frame.check_" + axis;
    fields(record, at, ["pixels","length_cm","tolerance_cm"]);
    const predicted = positive(record.pixels, at + ".pixels") * scale;
    const length = positive(record.length_cm, at + ".length_cm");
    const tol = record.tolerance_cm;
    if (!Number.isFinite(tol) || tol < 0 || tol >= length)
      fail(at + ".tolerance_cm", "填写独立标尺的绝对读数容差（cm），须小于标尺长度。");
    const residual = predicted - length;
    if (!Number.isFinite(predicted) || Math.abs(residual) > tol + 8 * Number.EPSILON * Math.max(length, predicted))
      fail(at, "标尺偏差超出容差；请检查裁框、同平面尺段和 mm/cm。");
    return {predicted_cm:predicted, measured_cm:length, tolerance_cm:tol, residual_cm:residual};
  }
  return {...frame, cm2_per_px:positive(xScale * yScale, "frame.area"),
    x_cm_per_px:xScale, y_cm_per_px:yScale,
    x_ruler:ruler(frame.check_x, xScale, "x"), y_ruler:ruler(frame.check_y, yScale, "y")};
}
function parseMask(source, at) {
  if (typeof source !== "string") fail(at, "缺少 PBM 文件。");
  const plain = source.replace(/#[^\r\n]*/g, " ").trim();
  const header = /^P1\s+([0-9]+)\s+([0-9]+)\s+/.exec(plain);
  if (!header) fail(at, "需要 ASCII PBM (P1) 文件；将黑色缺损导出为 P1。");
  const width = Number(header[1]), height = Number(header[2]);
  const count = width * height;
  if (!Number.isSafeInteger(count) || count < 1 || count > 16000000) fail(at, "PBM 须有 1 至 16000000 像素。");
  const bits = plain.slice(header[0].length).replace(/\s+/g, "");
  if (bits.length !== count || /[^01]/.test(bits)) fail(at, "PBM 像素数量或取值有误；只接受 0 与 1。");
  return {width,height,bits};
}
function measureMask(image, frame, at) {
  const {width,height,bits} = image;
  const {x,y,w,h} = frame;
  if (x + w > width || y + h > height) fail(at + ".frame", "工作框越过图像；核对原图尺寸和裁切位置。");
  const cols = Math.min(48,w), rows = Math.min(16,h);
  const ink = new Uint32Array(cols * rows), cells = new Uint32Array(cols * rows);
  let loss = 0, outside = 0;
  for (let row = 0; row < height; row++) {
    for (let col = 0; col < width; col++) {
      const bit = bits.charCodeAt(row * width + col) - 48;
      if (row < y || row >= y+h || col < x || col >= x+w) {
        outside += bit;
      } else {
        loss += bit;
        const bin = Math.floor((row-y)*rows/h)*cols + Math.floor((col-x)*cols/w);
        ink[bin] += bit; cells[bin]++;
      }
    }
  }
  const preview = [];
  for (let r = 0; r < rows; r++) {
    let line = "";
    for (let c = 0; c < cols; c++) {
      const k = r*cols+c;
      line += ink[k] === 0 ? "." : ink[k] === cells[k] ? "#" : "+";
    }
    preview.push(line);
  }
  return {image_px:[width,height],frame_pixels:w*h,loss_pixels:loss,black_outside:outside,preview};
}
function plan(job, readMask, issueBy) {
  fields(job, "job", ["schema","vat","profile","trial","stock","balance","frame","leaves","layout_note"]);
  if (job.schema !== 1) fail("schema", "使用版本 1 的输入文件。");
  const vat = label(job.vat,"vat"), p = job.profile, t = job.trial, s = job.stock;
  fields(p, "profile", ["id","fiber_batch","additives","press_dry"]);
  for (const key of ["id","fiber_batch","additives","press_dry"]) label(p[key],"profile."+key);
  fields(t,"trial",["id","profile","length_cm","width_cm","thickness_mm","dry_g"]);
  label(t.id,"trial.id"); profileMatch(t,"trial",p.id);
  for (const key of ["length_cm","width_cm","thickness_mm","dry_g"]) positive(t[key],"trial."+key);
  const bulk = positive(t.length_cm*t.width_cm*(t.thickness_mm/10)/t.dry_g,"trial.bulk");
  fields(s,"stock",["id","profile","dry_g_per_ml"]);
  label(s.id,"stock.id"); profileMatch(s,"stock",p.id); positive(s.dry_g_per_ml,"stock.dry_g_per_ml");
  const frame = calibration(job.frame);
  let retention = 1;
  if (job.balance !== undefined) {
    const b = job.balance;
    fields(b,"balance",["id","profile","fed_dry_g","recovered_dry_g"]);
    label(b.id,"balance.id"); profileMatch(b,"balance",p.id);
    retention = positive(positive(b.recovered_dry_g,"balance.recovered_dry_g")/
      positive(b.fed_dry_g,"balance.fed_dry_g"),"balance");
    if (retention > 1) fail("balance","全槽留着干重超过投料干重；检查去皮、干燥、单位及批号。");
  }
  if (!Array.isArray(job.leaves) || !job.leaves.length) fail("leaves","至少输入一张纸叶。");
  const issued = issueBy !== undefined;
  const by = issued ? label(issueBy,"签发人") : null;
  const layout = job.layout_note === undefined ? null : label(job.layout_note,"layout_note");
  if (issued && !layout) fail("layout_note","签发前填写同槽兼容性与各叶不重叠的摆位复核记录。");
  const seen = new Set();
  const total = {loss_cm2:0,retained_g:0,charged_g:0,stock_ml:0};
  const placed = [];
  const leaves = job.leaves.map((leaf, index) => {
    const at = "leaves[" + index + "]";
    fields(leaf,at,["id","profile","mask","target_mm","review","area_check","placement"]);
    const id = label(leaf.id,at+".id");
    if (seen.has(id)) fail(at+".id","叶号重复："+id);
    seen.add(id); profileMatch(leaf,at,p.id);
    const target = positive(leaf.target_mm,at+".target_mm");
    if (target !== job.leaves[0].target_mm) fail(at+".target_mm","单一均匀槽不能分配不同目标厚度；请按厚度另开槽单。");
    const mask = label(leaf.mask,at+".mask");
    let review = null;
    if (leaf.review !== undefined) {
      fields(leaf.review,at+".review",["by","note"]);
      review = {by:label(leaf.review.by,at+".review.by"),note:label(leaf.review.note,at+".review.note")};
    }
    if (issued && !review) fail(at+" "+id,"缺少缺损复核人或划分依据；检查原图、修订掩模后补记。");
    const image = parseMask(readMask(mask),at+" "+id+" "+mask);
    const measured = measureMask(image,frame,at+" "+id+" "+mask);
    const placement = leaf.placement;
    let envelope = null;
    if (placement !== undefined) {
      fields(placement,at+".placement",["dx_px","dy_px","footprint"]);
      for (const key of ["dx_px","dy_px"])
        if (!Number.isSafeInteger(placement[key]) || Math.abs(placement[key]) > 16000000)
          fail(at+".placement."+key,"填写带正负号的整数像素平移。");
      const path=label(placement.footprint,at+".placement.footprint");
      envelope=parseMask(readMask(path),at+" "+id+" footprint "+path);
    }
    placed.push(mapLeaf(id,frame,image,placement,envelope));
    const area = measured.loss_pixels * frame.cm2_per_px;
    let crosscheck = null;
    if (leaf.area_check !== undefined) {
      const check = leaf.area_check;
      fields(check,at+".area_check",["method","cm2","tolerance_cm2"]);
      label(check.method,at+".area_check.method");
      for (const key of ["cm2","tolerance_cm2"])
        if (!Number.isFinite(check[key]) || check[key] < 0) fail(at+".area_check."+key,"填写非负有限值（cm²）。");
      const delta = area - check.cm2;
      const agrees = Math.abs(delta) <= check.tolerance_cm2 + 8 * Number.EPSILON * Math.max(area,check.cm2);
      crosscheck = {...check,delta_cm2:delta,agrees};
      if (issued && !agrees) fail(at+" "+id+".area_check","独立面积读数超出容差，请复核工作框、黑白极性与人工判区。");
    }
    const retained = area * (target/10) / bulk;
    const charged = retained / retention;
    const volume = charged / s.dry_g_per_ml;
    const amounts = {loss_cm2:area,retained_g:retained,charged_g:charged,stock_ml:volume};
    for (const key of Object.keys(total)) {
      total[key] += amounts[key];
      if (measured.loss_pixels) positive(amounts[key],at+"."+key);
      if (!Number.isFinite(total[key])) fail(key,"合计超出数值范围。");
    }
    return {id,mask,target_mm:target,review,area_check:crosscheck,...measured,...amounts};
  });
  const available = frame.w * frame.h;
  const used = leaves.reduce((sum, leaf) => sum + leaf.loss_pixels, 0);
  const capacity = {
    used_px:used, frame_px:available, used_cm2:total.loss_cm2,
    frame_cm2:available * frame.cm2_per_px, remaining_px:available-used,
    remaining_cm2:(available-used) * frame.cm2_per_px, over:used > available
  };
  if (issued && capacity.over)
    fail("capacity","缺损合计 "+number(capacity.used_cm2)+" / "+number(capacity.frame_cm2)+" cm² 超框；请核对重复录入与同槽摆位后重签。");
  const registration=inspectLayout(placed,frame);
  if (issued && !registration.ok) fail("registration", registration.issues.map(describeIssue).join(" / "));
  return {schema:1,vat,capacity,registration,status:issued?"issued":"draft",issued_by:by,layout_note:layout,
    profile:p,trial:{...t,bulk_cm3_g:bulk},stock:s,balance:job.balance || null,
    retention_basis:job.balance?"whole-vat":"nominal",retention_fraction:retention,frame,leaves,total};
}

function number(value) { return Number(value.toPrecision(8)).toString(); }
function csvText(value) {
  let text = String(value);
  if (typeof value === "string" && /^\s*[=+\-@]/.test(text)) text = "'" + text;
  return '"' + text.replace(/"/g,'""') + '"';
}
function formatReport(r, format) {
  if (format === "svg") return require("./proof.cjs").proof(r);
  if (format === "json") return JSON.stringify(r,null,2) + "\n";
  if (format === "csv") {
    const header = ["kind","vat","status","issued_by","leaf","target_mm","loss_px","loss_cm2","retained_g","charged_g","stock_ml","stock_id","trial_id","retention_basis","retention_fraction","mask","review_by","frame_cm2","combined_loss_cm2","capacity_over","layout_ok","layout_issues","footprint_coverage"];
    const row = (kind,x) => [kind,r.vat,r.status,r.issued_by || "",x.id || "",x.target_mm ?? "",x.loss_pixels ?? "",x.loss_cm2,x.retained_g,x.charged_g,x.stock_ml,r.stock.id,r.trial.id,r.retention_basis,r.retention_fraction,x.mask || "",x.review?.by || "",r.capacity.frame_cm2,r.capacity.used_cm2,r.capacity.over,r.registration.ok,r.registration.issues.map(describeIssue).join(" | "),r.registration.coverage];
    return [header,...r.leaves.map(x=>row("LEAF",x)),row("TOTAL",r.total)]
      .map(cells=>cells.map(csvText).join(",")).join("\r\n")+"\r\n";
  }
  if (format !== "sheet") fail("format","选择 sheet、csv、json 或 svg。");
  const f = r.frame, p = r.profile, t = r.trial;
  const n = number;
  const lines = ["补纸槽浆量单  |  "+r.vat,
    r.status === "issued" ? "签发  "+r.issued_by : "草稿  ·  待核对原图及摆位",
    "", "合槽量  "+n(r.total.stock_ml)+" mL   瓶号 "+r.stock.id+"   浓度 "+n(r.stock.dry_g_per_ml)+" g/mL",
    "缺损 "+n(r.total.loss_cm2)+" cm²   成纸干重 "+n(r.total.retained_g)+" g   投料干重 "+n(r.total.charged_g)+" g",
    "计算基准  "+(r.balance ? r.balance.id+" 整槽称量；投干 "+n(r.balance.fed_dry_g)+" g，留干 "+n(r.balance.recovered_dry_g)+" g，留着 "+n(r.retention_fraction*100)+"%" : "名义全留着；未实测整槽损失，实际投料量需现场复核。"),
    "", "成形标定  "+t.id+"   "+n(t.length_cm)+" × "+n(t.width_cm)+" cm，压干厚 "+n(t.thickness_mm)+" mm，去皮干重 "+n(t.dry_g)+" g",
    "成形比体积 "+n(t.bulk_cm3_g)+" cm³/g   工艺 "+p.id+"   纤维 "+p.fiber_batch,
    "添加物 "+p.additives+"   压干 "+p.press_dry,
    "工作框  左 "+f.x+" 上 "+f.y+" 宽 "+f.w+" 高 "+f.h+" px；实宽 "+n(f.width_cm)+" × 高 "+n(f.height_cm)+" cm",
    "单位面积 "+n(f.cm2_per_px)+" cm²/px；X/Y 复尺偏差 "+n(f.x_ruler.residual_cm)+" / "+n(f.y_ruler.residual_cm)+" cm",
    "槽窗校验  "+n(r.capacity.used_cm2)+" / "+n(r.capacity.frame_cm2)+" cm²   "+(r.capacity.over ? "超框，暂缓签发；核对重复录入与同槽摆位。" : "面积未超框。"),
    "轮廓依据  "+({ "full-footprints":"各叶完整轮廓已配准。", "single-loss-only":"单叶仅测缺损；没有完整轮廓。", incomplete:"多叶工单缺少完整轮廓，暂缓签发。" }[r.registration.coverage]),
    ...r.registration.issues.map(describeIssue),
    "排布  "+(r.layout_note || "待填写"),"",
    "分叶明细  ·  框内 # 全损  + 部分缺损  . 完整（最多 48 × 16 格缩览）"];
  for (const leaf of r.leaves) {
    lines.push("",leaf.id+"    "+n(leaf.stock_ml)+" mL    目标 "+n(leaf.target_mm)+" mm    缺损 "+n(leaf.loss_cm2)+" cm²",
      "留干 "+n(leaf.retained_g)+" g；投干 "+n(leaf.charged_g)+" g；框内 "+leaf.loss_pixels+"/"+leaf.frame_pixels+" px；框外排除 "+leaf.black_outside+" 黑 px",
      leaf.mask+"   "+leaf.image_px.join(" × ")+" px   复核 "+(leaf.review ? leaf.review.by+" · "+leaf.review.note : "待复核"),
      ...leaf.preview.map(line=>"  "+line));
    if (leaf.loss_pixels === 0 || leaf.loss_pixels === leaf.frame_pixels)
      lines.push("复核提示  框内全"+(leaf.loss_pixels ? "黑" : "白")+"；请确认掩模极性及框位。");
    if (leaf.area_check) {
      const c = leaf.area_check;
      lines.push("面积复量  "+c.method+" "+n(c.cm2)+" ± "+n(c.tolerance_cm2)+" cm²；与掩模相差 "+n(c.delta_cm2)+" cm²   "+(c.agrees ? "相符" : "超差，暂缓签发"));
    }
  }
  lines.push("","配液按已知干纤维浓度计量；各叶份额用于合槽核算，实际局部分布取决于同槽流动。");
  if (r.source_sha256) {
    lines.push("","输入 SHA-256");
    for (const entry of r.source_sha256) lines.push(entry.name+"  "+entry.sha256);
  }
  return lines.join("\n")+"\n";
}
module.exports = { plan, formatReport };

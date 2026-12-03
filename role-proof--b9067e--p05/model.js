"use strict";
const RoleProof = (() => {
  const roles = [
    ["conceptualization", "Conceptualization", "概念构思"],
    ["data-curation", "Data curation", "数据整理"],
    ["formal-analysis", "Formal analysis", "形式分析"],
    ["funding-acquisition", "Funding acquisition", "经费获取"],
    ["investigation", "Investigation", "研究调查"],
    ["methodology", "Methodology", "方法设计"],
    ["project-administration", "Project administration", "项目管理"],
    ["resources", "Resources", "资源提供"],
    ["software", "Software", "软件开发"],
    ["supervision", "Supervision", "研究指导"],
    ["validation", "Validation", "结果验证"],
    ["visualization", "Visualization", "可视化"],
    ["writing-original-draft", "Writing – original draft", "撰写初稿"],
    ["writing-review-editing", "Writing – review & editing", "审阅修订"]
  ];
  const ids = roles.map(r => r[0]);
  const labels = {empty:"未分配", pending:"待确认", stale:"需重签", confirmed:"已确认"};
  function invalid(message) { throw new Error(message); }
  function shortText(value, max, name) {
    if (typeof value !== "string" || !value.trim() || value !== value.trim() ||
        value.length > max || /[\u0000-\u001f\u007f-\u009f\u2028\u2029]/u.test(value)) invalid(name + "无效");
  }
  function checkRoles(value) {
    if (!Array.isArray(value) || value.some(id => !ids.includes(id)) || new Set(value).size !== value.length)
      invalid("角色名称未知或重复");
  }
  function checkEvent(event) {
    if (!event || typeof event !== "object") invalid("回签记录格式错误");
    checkRoles(event.roles);
    if (!event.roles.length) invalid("回签记录缺少角色");
    shortText(event.source, 160, "回签依据");
    if (typeof event.at !== "string" || !Number.isFinite(Date.parse(event.at)) ||
       new Date(event.at).toISOString() !== event.at) invalid("回签时间无效");
  }
  function validate(book) {
    if (!book || book.schema !== 1 || !Array.isArray(book.people)) invalid("需要版本 1 工作簿");
    shortText(book.title, 120, "稿件标题");
    const used = new Set();
    for (const p of book.people) {
      if (!p || typeof p !== "object") invalid("作者数据无效");
      shortText(p.name, 80, "作者姓名");
      if (typeof p.id !== "string" || !/^[A-Za-z0-9][A-Za-z0-9_-]{0,23}$/.test(p.id)) invalid("作者短标识无效");
      if (used.has(p.id.toUpperCase())) invalid("作者短标识重复");
      used.add(p.id.toUpperCase());
      checkRoles(p.roles);
      if (!Array.isArray(p.history)) invalid("回签记录格式错误");
      for (const event of p.history) {
        checkEvent(event);
        if (event.replyVersion !== undefined && event.replyVersion !== roleVersion(p, event.roles))
          invalid("回签事件的回复版本与快照不符");
      }
    }
    return book;
  }
  function diff(person) {
    const last = person.history.at(-1);
    const before = last ? last.roles : [];
    return {
      added: ids.filter(id => person.roles.includes(id) && !before.includes(id)),
      removed: ids.filter(id => before.includes(id) && !person.roles.includes(id))
    };
  }
  function status(person) {
    if (!person.history.length) return person.roles.length ? "pending" : "empty";
    const delta = diff(person);
    return delta.added.length || delta.removed.length ? "stale" : "confirmed";
  }
  // CR1 bit positions are permanently bound to the 14 terms in declaration order.
  // This is a readable set identifier, scoped to the named manuscript and contributor.
  function roleVersion(person, assigned = person.roles) {
    const mask = ids.reduce((bits, id, index) => assigned.includes(id) ? bits | (1 << index) : bits, 0);
    return person.id + "/CR1-" + mask.toString(16).toUpperCase().padStart(4, "0");
  }
  function sign(person, source, at = new Date().toISOString(), replyVersion = "") {
    if (!person.roles.length) invalid("请先分配角色");
    const event = {at, source, roles:ids.filter(id => person.roles.includes(id))};
    if (replyVersion) {
      if (replyVersion !== roleVersion(person)) invalid("回复版本与当前角色不符，请核对稿件、作者及角色后重新取得回复。");
      event.replyVersion = replyVersion;
    }
    checkEvent(event);
    person.history.push(event);
  }
  const label = p => p.name + " [" + p.id + "]";
  const terms = list => roles.filter(r => list.includes(r[0])).map(r => r[1]);
  function statement(book, order, final) {
    const pending = book.people.filter(p => status(p) !== "confirmed");
    if (final && !book.people.length) invalid("请先添加作者");
    if (final && pending.length) invalid("仍有待确认作者");
    const lines = ["CRediT authorship contribution statement" + (final ? "" : " — DRAFT"), book.title, ""];
    if (!final && pending.length) lines.push("Pending confirmation: " + pending.map(label).join(", "), "");
    if (order === "person") {
      for (const p of book.people)
        lines.push(label(p) + ": " + (terms(p.roles).join(", ") || "(no roles assigned)") + ".");
    } else {
      for (const [id, name] of roles) {
        const names = book.people.filter(p => p.roles.includes(id)).map(label);
        if (names.length) lines.push(name + ": " + names.join(", ") + ".");
      }
    }
    return lines.join("\n");
  }
  function statementEvidence(book, order) {
    const statementText = statement(book, order, true);
    return {
      format:"role-proof/statement-evidence/1",
      title:book.title,
      order,
      statement:statementText,
      contributors:book.people.map(p => {
        const last = p.history.at(-1);
        return {id:p.id, name:p.name, version:roleVersion(p,last.roles), roles:[...last.roles],
          at:last.at, source:last.source, replyVersion:last.replyVersion || null};
      })
    };
  }
  function slip(book, person) {
    const changes = diff(person);
    const lines = [book.title, "贡献者复核单", label(person), "角色版本 · " + roleVersion(person), "当前状态 · " + labels[status(person)], "",
      "本次核对的角色", ...(terms(person.roles).length ? terms(person.roles) : ["（尚未分配）"])];
    if (person.history.length) {
      const last = person.history.at(-1);
      lines.push("", "上次回签 · " + last.at, "依据 · " + last.source,
        "上次角色 · " + terms(last.roles).join(", "), "新增 · " + (terms(changes.added).join(", ") || "无"),
        "移除 · " + (terms(changes.removed).join(", ") || "无"));
    }
    lines.push("", "请回复通讯作者，注明稿件标题和角色版本 " + roleVersion(person) + "。",
      "若同意，请写“同意上述角色”；如需修改，请列明要新增或移除的角色。");
    return lines.join("\n");
  }
  return {roleVersion,statementEvidence,roles,labels,validate,diff,status,sign,statement,slip,terms,label};
})();
if (typeof module !== "undefined") module.exports = RoleProof;

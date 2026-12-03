"use strict";

// ISBN-10 may end in X. EAN-13 always has a decimal check digit.
function eanDigit(body) {
  let sum = 0;
  for (let i = 0; i < body.length; i++) sum += Number(body[i]) * (i % 2 ? 3 : 1);
  return String((10 - sum % 10) % 10);
}

function identify(raw, scan = false) {
  let value = String(raw ?? "").trim();
  if (!value) return {error: "missing"};
  if (!scan) {
    value = value.replace(/^ISBN(?:-1[03])?\s*[:：]?\s*/i, "")
      .replace(/[\s\-\u2010\u2011]/g, "").toUpperCase();
    if (/^[0-9]{9}[0-9X]$/.test(value)) {
      const total = [...value].reduce((s, c, i) => s + (c === "X" ? 10 : Number(c)) * (10 - i), 0);
      if (total % 11) return {error: "checksum"};
      const body = "978" + value.slice(0, 9);
      return {isbn13: body + eanDigit(body), sourceLength: 10};
    }
  }
  if (!/^[0-9]{13}$/.test(value)) return {error: "format"};
  if (!/^(978|979)/.test(value)) return {error: "prefix"};
  if (value[12] !== eanDigit(value.slice(0, 12))) return {error: "checksum"};
  return {isbn13: value, sourceLength: 13};
}

function matchRange(table, prefix, digits) {
  const key = digits.slice(0, 7).padEnd(7, "0");
  const rule = (table[prefix] || []).find(rule => rule.lo <= key && key <= rule.hi);
  return {prefix, key, interval: rule ? rule.lo + "-" + rule.hi : null, length: rule?.length ?? null};
}

function segment(isbn13, snapshot) {
  const prefix = isbn13.slice(0, 3);
  const digits = isbn13.slice(3, 12);
  const groupRule = matchRange(snapshot.ean, prefix, digits);
  const evidence = [groupRule];
  if (!groupRule.length) return {status: "group_unconfirmed", evidence};
  const group = digits.slice(0, groupRule.length);
  const rest = digits.slice(groupRule.length);
  const publisherRule = matchRange(snapshot.groups, prefix + "-" + group, rest);
  evidence.push(publisherRule);
  if (!publisherRule.length || publisherRule.length >= rest.length) {
    return {status: "registrant_unconfirmed", evidence};
  }
  const n = publisherRule.length;
  return {status: "confirmed", parts: [prefix, group, rest.slice(0, n), rest.slice(n), isbn13[12]], evidence};
}

if (typeof module !== "undefined") module.exports = {eanDigit, identify, matchRange, segment};

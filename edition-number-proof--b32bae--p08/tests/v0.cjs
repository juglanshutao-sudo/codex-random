"use strict";
const assert = require("node:assert/strict");
const {identify, matchRange, segment, eanDigit} = require("../isbn.js");
const rule = (lo, hi, length) => ({lo, hi, length});
const snapshot = {
  ean: {
    "978": [rule("0000000", "0999999", 1), rule("1000000", "1299999", 2), rule("1300000", "1999999", 0)],
    "979": [rule("7000000", "7999999", 3)]
  },
  groups: {
    "978-0": [rule("0000000","2499999",2),rule("2500000","2999999",3),rule("3000000","3999999",0)],
    "978-12": [rule("0000000","9999999",2)],
    "979-712": [rule("0000000","9999999",3)]
  }
};
function fixed(body) { return body + eanDigit(body); }
function split(body) { return segment(fixed(body), snapshot); }
for (const [key, length] of [["0000000",1],["0999999",1],["1000000",2],["1299999",2],["1300000",0],["1999999",0],["2000000",null]]) {
  assert.equal(matchRange(snapshot.ean, "978", key).length, length);
  console.log("group", key, length);
}
for (const [key, length] of [["0000000",2],["2499999",2],["2500000",3],["2999999",3],["3000000",0],["3999999",0],["4000000",null]]) {
  assert.equal(matchRange(snapshot.groups, "978-0", key).length, length);
  console.log("registrant", key, length);
}
assert.equal(split("979712123456").evidence[1].key, "1234560");
assert.deepEqual(split("979712123456").parts.slice(0,4), ["979","712","123","456"]);
assert.deepEqual(split("978121234567").parts.slice(0,4), ["978","12","12","34567"]);
assert.equal(split("978039999994").status, "registrant_unconfirmed");
assert.equal(split("978139999994").status, "group_unconfirmed");
assert.deepEqual(identify("0-8044-2957-X"), {isbn13:"9780804429573",sourceLength:10});
assert.equal(identify("0-8044-2957-0").error, "checksum");
assert.equal(identify("9780804429570",true).error, "checksum");
assert.equal(identify("080442957X",true).error, "format");
console.log("ISBN-10 X ->", identify("0-8044-2957-X").isbn13);
console.log("979", JSON.stringify(split("979712123456")));
console.log("PASS: both closed boundaries, adjacent keys, zero and missing rules, right padding, X conversion, strict scan");


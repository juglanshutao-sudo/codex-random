"use strict";
// Export a real branching journal with an unfinished turn-token trial at its decision point.
const levels = require("./campaign"),
  J = require("./journal");
const byId = (id) => levels.find((level) => level.id === id);
const first = J.fresh(byId("first"));
function sow(book, pit, dir = 1) {
  J.append(book, { pit: pit.charCodeAt(0) - 65, dir }, false);
}
for (const pit of "CDCDBD") sow(first, pit);
first.cursor = 0;
sow(first, "A");
const winter = J.fresh(byId("winter"));
for (const pit of "CADB") sow(winter, pit);
const demo = {
  version: 1,
  active: "winter",
  books: { first: J.encode(first), winter: J.encode(winter) },
};
console.log(JSON.stringify(demo, null, 2));

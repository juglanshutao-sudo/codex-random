"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

const script = path.join(__dirname, "../journal.js");
const Journal = require(script);
const missions = [
  { id: "io", defaultB: -2, defaultV: 6 },
  { id: "europa", defaultB: 2, defaultV: 7.5 }
];

function memory() {
  const contents = new Map();
  return {
    getItem: key => contents.get(key) ?? null,
    setItem: (key, value) => contents.set(key, String(value))
  };
}

test("drafts and frame survive reload, and restoring a completed flight recalls its original controls", () => {
  const store = memory();
  const book = Journal.open(missions, store);
  assert.equal(book.status, "ready");
  assert.deepEqual(book.state.drafts, [{ b: -2, v: 6 }, { b: 2, v: 7.5 }]);
  book.select(1);
  book.setFrame("inertial");
  book.setDraft(1, -3.1, 8.5);
  assert.deepEqual(book.state.flights, []);
  const reloaded = Journal.open(missions, store);
  assert.equal(reloaded.state.active, 1);
  assert.equal(reloaded.state.frame, "inertial");
  assert.deepEqual(reloaded.state.drafts[1], { b: -3.1, v: 8.5 });
  reloaded.record(1, -3.1, 8.5);
  reloaded.setDraft(1, 0, 4);
  reloaded.select(0);
  const [flight] = reloaded.state.flights;
  assert.deepEqual(Object.keys(flight).sort(), ["b", "mission", "time", "v"]);
  assert.ok(Number.isSafeInteger(flight.time));
  reloaded.restore(flight);
  assert.deepEqual(Journal.open(missions, store).state, {
    active: 1, frame: "inertial",
    drafts: [{ b: -2, v: 6 }, { b: -3.1, v: 8.5 }], flights: [flight]
  });
});

test("a denied localStorage getter in a classic script leaves the game playable", () => {
  const context = { get localStorage() { throw Error("denied"); } };
  context.window = context;
  vm.runInNewContext(fs.readFileSync(script, "utf8"), context);
  const book = context.FlightJournal.open(missions);
  assert.equal(book.status, "unavailable");
  book.record(1, 5, 10);
  assert.equal(book.state.flights[0].mission, 1);
  assert.equal(book.setFrame("inertial"), "unavailable");
  assert.equal(book.state.frame, "inertial");
});

test("corrupt, oversized and incompatible records recover, while valid rows in a damaged journal survive", () => {
  const store = memory();
  for (const broken of ["{", JSON.stringify({ version: 0 }), " ".repeat(50000)]) {
    store.setItem(Journal.key, broken);
    const book = Journal.open(missions, store);
    assert.equal(book.status, "recovered");
    assert.equal(book.state.active, 0);
    assert.deepEqual(book.state.flights, []);
  }
  store.setItem(Journal.key, JSON.stringify({
    version: 1, active: 1, frame: "arbitrary",
    drafts: [{ b: -1.3, v: 9 }, { b: 1.21, v: 7 }],
    flights: [
      { mission: 0, b: 0, v: 6, time: 100 },
      { mission: 1, b: "2", v: 7, time: 101 },
      { mission: 1, b: 1.01, v: 7, time: 102 },
      { mission: 2, b: 2, v: 7, time: 103 },
      { mission: 1, b: 2, v: 11, time: 104 },
      { mission: 1, b: 2, v: 7, time: 1e20 },
      { mission: 1, b: { toString: false }, v: 7, time: 105 }
    ]
  }));
  const book = Journal.open(missions, store);
  assert.equal(book.status, "recovered");
  assert.equal(book.state.frame, "planet");
  assert.equal(book.state.active, 1);
  assert.deepEqual(book.state.drafts, [{ b: -1.3, v: 9 }, { b: 2, v: 7.5 }]);
  assert.deepEqual(book.state.flights, [{ mission: 0, b: 0, v: 6, time: 100 }]);
  book.select(0);
  assert.equal(Journal.open(missions, store).status, "ready");
});

test("a quota failure retains the flight locally and retries all unsaved edits", () => {
  const store = memory();
  const write = store.setItem;
  store.setItem = () => { throw Error("quota"); };
  const book = Journal.open(missions, store);
  assert.equal(book.record(0, -5, 10), "save-failed");
  book.setDraft(1, 4.2, 6.1);
  assert.equal(book.state.flights.length, 1);
  assert.deepEqual(Journal.open(missions, store).state.flights, []);
  store.setItem = write;
  assert.equal(book.setFrame("inertial"), "ready");
  assert.deepEqual(Journal.open(missions, store).state, book.state);
  assert.deepEqual(book.state.drafts[1], { b: 4.2, v: 6.1 });
});

test("the latest thirty distinct flights survive, and a repeat moves to the front", () => {
  const store = memory();
  const book = Journal.open(missions, store);
  for (let i = 0; i < 35; i++) book.record(0, i / 10, 6);
  book.record(0, 1, 6);
  const { flights } = Journal.open(missions, store).state;
  assert.equal(flights.length, 30);
  assert.equal(flights[0].b, 1);
  assert.equal(flights[1].b, 3.4);
  assert.equal(flights.at(-1).b, 0.5);
  assert.equal(new Set(flights.map(row => row.b)).size, 30);
  book.record(1, 1, 6);
  assert.deepEqual(book.state.flights.slice(0, 2).map(row => row.mission), [1, 0]);
});

test("an older open tab preserves independent completed flights and edits on its next save", () => {
  const store = memory();
  const first = Journal.open(missions, store);
  const second = Journal.open(missions, store);
  first.setDraft(0, 0.3, 8);
  first.record(0, 0.3, 8);
  second.setFrame("inertial");
  second.record(1, -2, 5);
  first.setDraft(1, 1.5, 9);
  const { drafts, frame, flights } = Journal.open(missions, store).state;
  assert.equal(frame, "inertial");
  assert.deepEqual(drafts, [{ b: 0.3, v: 8 }, { b: 1.5, v: 9 }]);
  assert.deepEqual(flights.map(row => row.mission), [1, 0]);
});

test("invalid selections and off-grid numbers cannot enter the journal via its API", () => {
  const book = Journal.open(missions, memory());
  for (const args of [[2, 2, 5], [0, -5.1, 9], [0, 1.01, 5], [0, 2, "6"], [0, NaN, 6]]) {
    assert.throws(() => book.record(...args), RangeError);
  }
  assert.throws(() => book.setDraft(0, 0, 3.9), RangeError);
  assert.throws(() => book.select(-1), RangeError);
  assert.throws(() => book.setFrame("sun"), RangeError);
  assert.deepEqual(book.state.flights, []);
});

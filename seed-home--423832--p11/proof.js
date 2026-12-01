"use strict";
const fs = require("node:fs");
const E = require("./engine"),
  levels = require("./campaign");
const [cmd, arg] = process.argv.slice(2);
try {
  if (cmd === "list") {
    for (const l of levels) {
      const start = { board: [...l.pits, 0], turns: l.turns || 0 };
      const { root, graph } = E.analyse(start);
      console.log(
        [
          l.id,
          root.best === null ? "closed" : root.best.length + " choices",
          root.wins + " lines",
          graph.size + " reachable positions",
        ].join(" | "),
      );
    }
  } else if (cmd === "make") {
    const level = levels.find((l) => l.id === arg);
    if (!level) throw new Error("Unknown plot. Run node proof.js list.");
    console.log(
      JSON.stringify(
        E.certificate({ board: [...level.pits, 0], turns: level.turns || 0 }),
        null,
        2,
      ),
    );
  } else if (cmd === "check") {
    if (!arg) throw new Error("Supply a proof JSON file.");
    const proof = JSON.parse(fs.readFileSync(arg, "utf8"));
    if (!E.verify(proof)) throw new Error("Invalid proof.");
    console.log(
      "Valid " + proof.type + " proof for " + E.stateKey(proof.start),
    );
  } else throw new Error("Usage: node proof.js list | make PLOT | check FILE");
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

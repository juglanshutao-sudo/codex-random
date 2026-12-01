"use strict";
const SeedCampaign = [
  {
    id: "first",
    name: "First planting",
    group: "Primer",
    pits: [2, 2, 2, 2],
    note: "Pit C holds two seeds. Count two spaces clockwise to reach Home.",
  },
  {
    id: "fork",
    name: "Forked stem",
    group: "Field studies",
    pits: [2, 2, 1, 3],
    note: "Three openings land in Home. Only one leaves a harvestable field.",
  },
  {
    id: "wide",
    name: "Five furrows",
    group: "Field studies",
    pits: [0, 1, 2, 1, 1],
    note: "A fifth pit lengthens the trip. Look one lift beyond the landing.",
  },
  {
    id: "silence",
    name: "Silent plot",
    group: "Diagnosis",
    pits: [2, 5, 5, 0],
    diagnostic: true,
    note: "Can this plot be cleared? Finish it or declare the starting position impossible.",
  },
  {
    id: "twins",
    name: "Twin harvest",
    group: "Field studies",
    pits: [2, 0, 1, 5],
    note: "Two complete harvests are possible. Find a line, then trace another branch.",
  },
  {
    id: "mystery",
    name: "The survey",
    group: "Diagnosis",
    pits: [3, 3, 1, 1, 1],
    diagnostic: true,
    note: "Test the starting position. A stranded relay proves only one attempt failed.",
  },
  {
    id: "wind",
    name: "Against the wind",
    group: "Turn-token trials",
    pits: [1, 1, 4, 3],
    turns: 1,
    note: "Spend one token to sow counterclockwise for an entire move. The next choice returns to clockwise.",
  },
  {
    id: "graft",
    name: "The graft",
    group: "Turn-token trials",
    pits: [2, 3, 2, 2],
    turns: 1,
    note: "The first safe harvest can hide a dead end. Choose when to spend your one reverse sow.",
  },
  {
    id: "winter",
    name: "Last light",
    group: "Turn-token trials",
    pits: [4, 4, 2, 2],
    turns: 1,
    note: "One harvest line survives. Keep your reverse token until the field is ready.",
  },
];
if (typeof module !== "undefined" && module.exports)
  module.exports = SeedCampaign;

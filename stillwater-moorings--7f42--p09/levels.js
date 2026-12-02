const Campaign = [
  {
    name: "Gull Post",
    district: "Inner harbor",
    note: "A letter for the keeper. Row east onto the arrow and let the flood carry you.",
    recipients: ["Lightkeeper"],
    rows: ["###...#", "#..##.#", "S>..*.D", "..#..##", "#...###"],
  },
  {
    name: "Crosswind Cut",
    district: "West inlet",
    note: "The arrows reverse after every stroke. On the ebb, a westward stroke can carry you south.",
    recipients: ["Net mender"],
    rows: [".D..###", ".#.####", "><#.<<#", "M##^.S.", ".>*<#^#"],
  },
  {
    name: "Latchwater",
    district: "North spit",
    note: "Your launch is a mooring too. Choose the tide before you enter the narrow throat.",
    recipients: ["Bell ringer"],
    rows: ["#######", "#######", "D.###^S", "*v<.>^#", ".#.^#M#"],
  },
  {
    name: "Saltmarket",
    district: "Outer roads",
    note: "Two addresses, one berth. Deliver in either order. Ebb arrows can shorten the crossing.",
    recipients: ["Fishmonger", "Salt merchant"],
    rows: [".#^.^.<", ".*<*.#.", ">#.##<<", ".D#.v.#", "M<#S#<#"],
  },
  {
    name: "Pilot’s Rest",
    district: "Pilot sound",
    note: "A second mooring lies in the northwest. Its ring gives you a place to change the tide.",
    recipients: ["Pilot house", "Sailmaker"],
    rows: ["M##.<>v", ".^#*D.>", "#^.vv#.", "<<##.>#", "#S.#*<v"],
  },
  {
    name: "Last Light",
    district: "Beacon reach",
    note: "Three letters before the last light goes out. The north berth is open only after the final delivery.",
    recipients: ["East lookout", "Chandlery", "Harbormaster"],
    rows: ["#D.#^#.", "##v.M#*", "v^#.^#.", "*S*>...", "><.####"],
  },
];
if (typeof module !== "undefined") module.exports = Campaign;

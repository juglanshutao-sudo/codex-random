(function(root){
  const levels=[
    {name:'First light',berth:'Slipway',note:'Push the amber triangle onto its matching outline. Start by steering right.',rows:[
      '#########',
      '###...###',
      '#..@A!.a#',
      '#.....###',
      '##...####',
      '#########']},
    {name:'Latch lane',berth:'East lock',note:'A striped gate seals behind the last occupant. Send the triangle through before you cross.',rows:[
      '#########',
      '#...#.a.#',
      '#..A!...#',
      '#..@#...#',
      '#########']},
    {name:'Two bills',berth:'Customs',note:'Amber triangles and teal rings have separate berths. You can push a crate off a berth.',rows:[
      '#########',
      '#a...#..#',
      '#..B....#',
      '#.!.A.b.#',
      '#.@..#..#',
      '#########']},
    {
      "name": "Turntable",
      "berth": "West pier",
      "note": "A tight turnaround links the two loads. Spare the gate until its approach is clear.",
      "rows": [
        "#########",
        "#...#...#",
        "#.!.ab.!#",
        "##.A..B##",
        "#...#..@#",
        "#########"
      ]
    },
    {
      "name": "Cross tide",
      "berth": "Tidal lock",
      "note": "Both gates can close. Which cargo needs the outer loop first?",
      "rows": [
        "#########",
        "#...#..@#",
        "#.......#",
        "##.B!A.##",
        "#..!#.ba#",
        "#########"
      ]
    },
    {
      "name": "Dead freight",
      "berth": "Dry dock",
      "note": "Try a temporary parking spot. The tight central berth must stay accessible.",
      "rows": [
        "#########",
        "#.!.#...#",
        "#.......#",
        "##AaB.!##",
        "#.b@#...#",
        "#########"
      ]
    },
    {
      "name": "Third watch",
      "berth": "Signal quay",
      "note": "The coral cross joins the manifest. Mind the working space behind each load.",
      "rows": [
        "#########",
        "##..c#..#",
        "#..aA!B.#",
        "#....#!.#",
        "#b..C...#",
        "###..@###",
        "#########"
      ]
    },
    {
      "name": "Last departure",
      "berth": "Outer harbor",
      "note": "Clear all three bills in a compact yard. Even a berth can be temporary storage.",
      "rows": [
        "#########",
        "#.!.#...#",
        "#b.a.@..#",
        "##C.BA.##",
        "#...#!c.#",
        "#########"
      ]
    },
  ];
  if (typeof module==='object' && module.exports) module.exports=levels;
  else root.Yards=levels;
})(globalThis);

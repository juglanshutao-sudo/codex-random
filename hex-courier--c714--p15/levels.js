(function (root) {
  "use strict";
  const levels = [
    {
      id:"saltmere", name:"Saltmere Sound", region:"Eastern shoals", difficulty:"Apprentice", period:4,
      note:"Take the harbour letter from A to its matching flag. Ringed hexes show where you can land next turn.",
      map:["  ...  "," ..1.. ","..1.2.."," .2... ","  ..1  "], start:[0,2], flood:{"1":[1,2],"2":[2,3]},
      mail:[{name:"Harbour letter",from:[2,1],to:[6,2],origin:"Post quay",dest:"East beacon"}]
    },
    {
      id:"sill", name:"Sill Crossing", region:"Barrier coast", difficulty:"Apprentice",period:4,
      note:"The stone sill is the only crossing. Wait on high ground until your landing hex is dry.",
      map:["..    .."," ..  .. ","...12..."," ..  .. ","..    .."], start:[0,2], flood:{"1":[2,3],"2":[0,3]},
      mail:[{name:"Tide tables",from:[2,2],to:[7,2],origin:"Gauge house",dest:"Sill light"}]
    },
    {
      id:"turnstone",name:"Turnstone Reach",region:"Western estuary",difficulty:"Journeyman",period:5,
      note:"Two letters share a crossing. Carry both at once or finish each run separately.",
      map:[" ..2.. ","...1.. "," .13.. ","..2 1.."," ...1.."],start:[1,4],flood:{"1":[1,2],"2":[3,4],"3":[0,1,4]},
      mail:[{name:"Pilot’s chart",from:[0,1],to:[5,4],origin:"Pilot quay",dest:"Watch house"},{name:"Launch permit",from:[5,1],to:[2,4],origin:"Outer pier",dest:"Slipway"}]
    },
    {
      id:"needle",name:"Needle Passage",region:"Outer islands",difficulty:"Journeyman",period:5,
      note:"Three narrow sills open at different phases. Read the tide forecast before committing to a crossing.",
      map:["..   ...","...  2.."," ..12.. "," ..  3. "," ...1.. "],start:[0,0],flood:{"1":[1,2,3],"2":[0,4],"3":[2,3]},
      mail:[{name:"Light dues",from:[2,4],to:[7,0],origin:"South house",dest:"North light"},{name:"Keeper’s order",from:[2,1],to:[5,4],origin:"Store quay",dest:"Needle point"}]
    },
    {
      id:"tern",name:"Tern Archipelago",region:"Northern approaches",difficulty:"Master",period:6,
      note:"Three dispatches circle the bay. Every parcel has its own pickup and landing station.",
      map:[" ...1.. ",".. 2 ..."," ..31.. ","..1 2.. "," ..3 ...","  ..1.. "],start:[1,2],flood:{"1":[1,2,3],"2":[3,4,5],"3":[0,1,5]},
      mail:[{name:"Weather slip",from:[1,0],to:[6,5],origin:"Tern head",dest:"South light"},{name:"Ferry tickets",from:[1,4],to:[7,1],origin:"Old harbour",dest:"Ferry steps"},{name:"Survey notes",from:[6,3],to:[0,1],origin:"Outer bank",dest:"Survey pier"}]
    },
    {
      id:"lastpost",name:"Last Post Strait",region:"The tidal race",difficulty:"Master",period:6,
      note:"Four shoals open in an eastbound wave. The crossing is one-way. Collect every west-bank letter before you commit.",
      map:["..      ..",".       ..","..1234....","..      .."],start:[0,0],
      flood:{"1":[1,2,3,4,5],"2":[0,2,3,4,5],"3":[0,1,3,4,5],"4":[0,1,2,4,5]},
      mail:[{name:"Departure list",from:[1,3],to:[9,0],origin:"West stairs",dest:"Packet quay"},{name:"Final telegram",from:[0,2],to:[9,3],origin:"Cable hut",dest:"East tower"}]
    }
  ];
  if (typeof module !== "undefined") module.exports = levels; else root.Levels = levels;
})(globalThis);

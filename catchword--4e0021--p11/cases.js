// Original fiction. Alpha and beta are modern shelf labels, not ordering marks.
(function(root) {
  const sheet=(name, ...leaves)=>({name,leaves});
  const leaf=(title,recto,verso,mark={})=>({title,recto,verso,...mark});
  const sig=(leaf,position,title,note,hint)=>({kind:"signature",leaf,position,title,note,hint});
  const cw=(leaf,opens,title,note,hint)=>({kind:"catchword",leaf,opens,title,note,hint});
  const txt=(leaf,later,title,note,hint)=>({kind:"text",leaf,later,title,note,hint});
  const witness=(name,role,says,leaf,later)=>({name,role,says,claim:{kind:"text",leaf,later}});
  const cases=[
    {
      id:"bell", roman:"I", title:"The Bell Without a Tongue", place:"Sedge Ferry", date:"March, 1681",
      premise:"A ferryman took a copper from every boat that crossed in the fog. Two witnesses remember a different order for the town’s printed instructions. Had mercy already been printed when the charge appeared?",
      start:[{sheet:1,flip:0},{sheet:0,flip:1},{sheet:2,flip:1}],
      sheets:[
        sheet("Reed",
          leaf("Soundings","Mist made the opposite bank a matter of faith. All morning I threw pebbles into the ferry lane and waited for the sound of boards.","A brass mouth hung in the ferry house. Somebody had taken its tongue. The bellman tied a pebble in a stocking and went on striking.",{catchword:"Copper"}),
          leaf("Erratum","Set down the sum in the margin. Eight coppers are fewer than the strokes needed to call the widows across.","Our ferryman put the money on a windowsill in eight small towers. He has asked the printer to send a little wind. Nobody has asked him for a receipt.")),
        sheet("Twine",
          leaf("Charge","Each boat for passage shall yield one copper. Where the bell cannot be heard the ferryman shall collect at the landing.","There is a hole in the middle of the toll plate. A finger thrust through looks exactly like the little tongue the bell has lost."),
          leaf("Tender","Copper kept the smell of hands long after the last crossing. The boy who cleared the till could tell a farthing from a button in the dark.","He found eight counters with a square bite at one edge. Eight boats had gone over in the mist. Eight women had come back on foot.",{signature:"F ii"})),
        sheet("Lamp",
          leaf("Remission","Let mourners pass with empty hands. A bell is to be rung for the dead and no coin taken while the sound hangs over the channel.","In the margin a compositor has drawn a hand with the thumb tucked in. Empty hands still know how to make a fist."),
          leaf("Refrain","Hear again the remission printed earlier in this gathering. “Empty hands,” we said, and held them out for all the town to see.","The printer set the words from the women’s mouths. Their hands left pale moons in the wet ink at the foot of his proof."))
      ],
      clues:[
        sig(3,2,"The F ii signature","The small “F ii” printed on Twine β recto signs the second leaf of gathering F. Its mate remains attached.","Count leaves from the beginning. A mark on one half fixes a position near the far end for its mate."),
        cw(0,[3],"The surviving catchword","Reed α verso ends with the catchword “Copper”. Find which recto opens with that word.","Inspect the first printed word of each recto. A verso catchword points across the turn to the next leaf."),
        txt(4,5,"The women’s refrain","The Refrain explicitly quotes the Remission as printed earlier in this gathering. Both belong to the Lamp sheet.","Find the two Lamp leaves. The quotation is a reference to reading order, despite the lack of dates.")
      ],
      witnesses:[
        witness("Edwin Pike","ferry clerk","The Charge stood before the Remission. The copper was the first instruction we had.",2,4),
        witness("Nan Ellis","washerwoman","The Remission stood before the Charge. The printer had already left a way across for us.",4,2)
      ],
      resolution:"Nan took the eight coppers from the sill and bought the printer a brass spoon. He hung it in the empty bell. Each morning the ferryman heard one clean note for every free crossing. The gathering establishes what the town printed. The ferryman’s reason for taking the money stays with him."
    },
    {
      id:"salt",roman:"II",title:"An Ounce for the Sea",place:"Salt Staithe",date:"October, 1682",
      premise:"A flood left white lines on every door in the salt quarter. The relief committee’s book survives in three sheets. Did its exemption precede the disputed weighing rule?",
      start:[{sheet:1,flip:1},{sheet:2,flip:0},{sheet:0,flip:1}],
      sheets:[
        sheet("Crane",
          leaf("Bench","Nobody sat at the weighing bench after the tide withdrew. The wet wood wore a skirt of crystals that pricked a hand laid upon it.","A child rubbed one crystal on her tongue. She spat it out. Her own tears had tasted better.",{signature:"K ii"}),
          leaf("Weighing rule","Salt shall be weighed by the doorway measure, one heap to each lintel remaining above the flood line.","The clerk made his rounds carrying a little square frame. At the first homeless family he measured the space between two shoulders.")),
        sheet("Net",
          leaf("Exemption","Households without a lintel may draw their allowance from the common barrel. Take the name by voice when no door survives.","The type is broader here. A compositor borrowed the capital H from a funeral notice, and never gave it back.",{catchword:"Salt"}),
          leaf("Scoop","Tin gives a high dry note when a scoop is full. That week the sound came half a beat too soon.","One elder thought the hinge had rusted. Its maker took the scoop apart, and found a small salt fish asleep in the seam.")),
        sheet("Comb",
          leaf("Deposition","Under the words of the Exemption printed earlier in this gathering I make my mark. My door has gone downriver with its hinges still on.","Mary, who could write her name, drew the shape of her door instead. There was a place for six people in the drawing."),
          leaf("Tide line","Salt had flowered along the edge of the cradle. Our youngest woke with white hair and asked whether she had grown old in the night.","Her mother carried the cradle to the square. A dozen people had brought doors for tables and discovered they would float."))
      ],
      clues:[
        cw(2,[1,5],"A common opening","Net α verso carries “Salt”. Both the Weighing rule and the Tide line open with this word. The catchword survives intact.","Two rectos start alike. Keep both options alive until the rest of the gathering is in place."),
        txt(2,4,"Mary’s deposition","The Deposition invokes the Exemption printed earlier in this very gathering. Its binding edge survives.","Locate the exemption and the signed deposition. Mary is describing the printer’s sequence."),
        sig(0,2,"Salt bloom around K ii","Enough ink remains on Crane α recto to read “K ii”, marking the second leaf of gathering K.","The signed leaf and its conjugate must occupy symmetrical positions.")
      ],
      witnesses:[
        witness("Mary Hake","net mender","The Exemption stood before the Weighing rule. People without doors had a claim in print.",2,1),
        witness("Joss Pell","weighmaster","The Weighing rule stood before the Exemption. We improvised the allowance afterward.",1,2)
      ],
      resolution:"Mary copied the exemption onto her drawing of a door. She tacked the sheet between two empty jambs, where all winter it opened in the wind. When the committee renewed the allowance it struck out the word household and wrote person. The scoop went back to measuring salt."
    },
    {
      id:"blue",roman:"III",title:"The Blue Names",place:"Pilot House",date:"June, 1684",
      premise:"A pilot boat returned without its crew. Blue names were struck across the harbour roll. Two readers disagree about whether the printer’s test impression appeared before the muster.",
      start:[{sheet:3,flip:1},{sheet:1,flip:0},{sheet:2,flip:1},{sheet:0,flip:0}],
      sheets:[
        sheet("Star",
          leaf("Undertaking","Blue ink is lent for the names of those who have no stone. Whoever sets them shall return the letters to their proper case.","The apprentice counted the letters by the notches in their feet. One lowercase e kept falling on its face."),
          leaf("Window","Glass above the press held a map of the anchorage in salt. A housefly made an unsurveyed path from the town to the shoal.","By evening there were two windows to look out of. The second was a blank in the text roughly the length of a name.",{signature:"M iii"})),
        sheet("Oar",
          leaf("Return","Blue has soaked through the roll. Hold it to a window and a man on the far side can read his name from the street.","The page went into the harbour office. A woman who had bought no copy could still see her brother there, looking out."),
          leaf("Test impression","Try the colour on waste before we trust it with a name. A thread of wool will show whether it fades in salt.","On the first proof a capital R lists to port. The apprentice slipped a sliver of chart beneath its shoulder.")),
        sheet("Pin",
          leaf("Shoal","Beyond the breakwater we heard the men before we saw their empty boat. It was the blocks squealing in two different keys.","A hawser dragged behind it. Every few fathoms somebody had knotted a pilot’s whistle into the rope."),
          leaf("Type case","Lead remembers pressure, the printer said. Turn a letter over and there will be a small dark square where somebody asked it to speak.","The black ink was put away. Blue had to be stirred with a goose quill or the colour clung to the bottom of the pot.",{catchword:"Blue"})),
        sheet("Keel",
          leaf("Muster","Call the names by the lantern. There is a place at the end of the roll for the child who carried the key.","The child came out of the sail loft with a white line round her neck where the string had been. She put the key down on the names."),
          leaf("Receipt","Against the Undertaking printed earlier in this gathering I return the blue letters. Two have nicked feet. All have been washed.","Before distributing the type the apprentice held it up to the window. Each letter cast a shadow in the shape of an empty boat.",{catchword:"Blue"}))
      ],
      clues:[
        cw(5,[0,2],"The first blue catchword","Pin β verso has “Blue” at its foot. Two rectos begin with Blue. This is one of two distinct catchword impressions.","Check the two blue openings against the two different versos. Neither opening can be next in two places."),
        sig(1,3,"The third leaf of M","Star β recto bears “M iii”. Its printed signature identifies the third leaf of this gathering.","With eight leaves, third from the front has a mate third from the back."),
        cw(7,[0,2],"The second blue catchword","Keel β verso also carries “Blue”. Its following recto must be the Undertaking or the Return.","If one blue opening follows the Receipt, which other opening can follow the Type case?"),
        txt(0,7,"The returned letters","The Receipt returns the letters against the Undertaking printed earlier in this gathering. A paid receipt can date a transaction, but this one explicitly refers to the order in print.","Read the first lines of the Undertaking and the Receipt. Take their reference to the gathering literally.")
      ],
      witnesses:[
        witness("Perrin Ash","harbour notary","The Muster came before the Test impression. It read to me like a list already closed.",6,3),
        witness("Ada Sow","press apprentice","The Test impression came before the Muster. I tried the blue before the names were called on paper.",3,6)
      ],
      resolution:"Ada left the nick in the R. At noon the harbour office laid a white curtain behind the roll, and the street filled quietly with readers. When the pilot boat was sold, the apprentice bought its bell for the weight of its bronze. She set it above the press so the names would have a sound."
    }
  ];
  if(typeof module!=="undefined" && module.exports) module.exports=cases;
  root.CatchwordCases=cases;
})(globalThis);

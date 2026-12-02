/* All characters, correspondence and exhibits in Bell House are original fiction. */
const Story = (() => {
  const witnesses = {
    orla: {
      name: "Orla Vale",
      role: "Sound engineer",
      address: "Bench No. 2, Wharf Lane",
      sign: "Yours at the bench,",
    },
    may: {
      name: "May Finch",
      role: "Supper cook",
      address: "The back kitchen, Moss Street",
      sign: "With a place set for you,",
    },
    ivo: {
      name: "Ivo Reed",
      role: "Records clerk",
      address: "Returns window, Town Hall",
      sign: "Entered in my own hand,",
    },
  };
  const exhibits = [
    {
      id: "leader",
      title: "The grease-pencil leader",
      type: "Tape fragment",
      short: "Leader strip",
      ink: "blue",
      mark: "B · 7½",
      inscription: "Blue stripe. White leader. B in grease pencil.",
      letter: [
        "When Bell House closed, someone recorded our last supper. The town says the recording was a gift. The kitchen says we only lent the room. On Thursday the listening booth opens, and I need to know what may go through its little speaker.",
        "This strip came loose from the tin. I can send each original once. Choose whose hands ought to hold it.",
      ],
      sender: "Ada Pym, custodian",
    },
    {
      id: "tally",
      title: "The butter-stained tally",
      type: "Kitchen account",
      short: "Supper tally",
      ink: "sand",
      mark: "12 + 1",
      inscription: "Twelve settings. One extra saucer. A ring of butter.",
      letter: [
        "At the bottom of the biscuit tin I found our seating count. Twelve upright strokes and one on its side, where the butter has made the paper transparent. No names.",
        "One person remembers twelve speaking voices. Another remembers a whole room keeping quiet until the plates were cleared. I should like the sideways stroke explained.",
      ],
      sender: "Ada Pym, custodian",
    },
    {
      id: "ticket",
      title: "The split cloakroom ticket",
      type: "Counterfoil",
      short: "Claim ticket",
      ink: "rose",
      mark: "No. 031",
      inscription: "031 on both halves. The left edge is clipped.",
      letter: [
        "A folded ticket fell out of the dismantled hatch this morning. The children used to feed their pennies through there and listen to them roll. Both halves carry thirty-one.",
        "I had thought a ticket proved somebody went home with something. Here we seem to have kept both ends.",
      ],
      sender: "Ada Pym, custodian",
    },
    {
      id: "carbon",
      title: "The violet carbon",
      type: "Transfer rider",
      short: "Carbon rider",
      ink: "lilac",
      mark: "See over.",
      inscription: "Received with conditions overleaf. A violet thumbprint.",
      letter: [
        "The last original is so thin I can read the kitchen clock through it. Across the front someone typed RECEIVED. The back has a ring of small handwriting; the last line runs under a violet thumb.",
        "The booth opens tomorrow. The screwdriver and the brass key are lying beside one another on my desk. I would rather use the right one.",
      ],
      sender: "Ada Pym, custodian",
    },
  ];
  const replies = {
    leader: {
      orla: [
        "Magnetic tape is brown. The white stuff you've sent me is what takes the punishment when a reel starts. I cut blue stripes into the leader on our listening copies. The dining-room master went on red.",
        "B was my bench letter. That part I can own. A length of leader on its own doesn't tell me which tin to put on a machine.",
      ],
      may: [
        "I held it up against my apron. It is about the width of the ribbon we tied round the cutlery. I had remembered the machine as a great hungry thing. Imagine a whole room going through this little belt.",
        "I didn't mark it. When people ask me who pressed the button I keep seeing my own hands, both of them wet to the elbow.",
      ],
      ivo: [
        "I have entered one length of striped material, marked B. The B in our accession list stands for building. It would be a mistake to carry that meaning across to a mark in grease pencil.",
        "I was the one who wrote ‘Bell House, contents’ on the old list. There was one line left on the page. I have regretted the economy of it ever since.",
      ],
    },
    tally: {
      orla: [
        "The recorder's counter had three wheels. It never printed numbers or made strokes on paper. Whatever you're counting here, it isn't turns of the spool.",
        "I do remember a saucer under the microphone stand. The table rocked any time somebody reached for the salt. We took the saucer out when the tea came.",
      ],
      may: [
        "I counted bowls, love. Twelve to eat and the sideways stroke for a saucer where anybody could leave a house key. If you wanted a turn with the tape some evening, that was how you said so. Nobody had to put their name down.",
        "My sister left the oddest key of the lot. It had no teeth. She had changed her lock by then and she didn't want to be left out.",
      ],
      ivo: [
        "The strokes are in somebody's lap-hand, slanting up because the page had no desk under it. Attendance normally came to me on lined foolscap.",
        "I cannot put twelve signatures where there are twelve marks. I used to do that sort of addition downstairs, and then a boy who had come back for seconds became two boys forever.",
      ],
    },
    ticket: {
      orla: [
        "Thirty-one is the tray number we used for sleeves; a clip on the left meant the small listening spool. I used to take a bite out with my nail scissors. You can see where the blades met twice.",
        "The ticket identifies a sleeve. The tape itself could still have been wound onto it later. I wouldn't start a motor on a sleeve's say-so.",
      ],
      may: [
        "Everybody talks about our cloakroom as if we had a girl in a black dress to take your hat. We had a broom handle between two hooks. The tickets were leftovers from the Christmas draw.",
        "I tore those things one-handed while I served, and my tears always ran crooked. Somebody cut this one neat.",
      ],
      ivo: [
        "There are two sorts of receipt. The sort you put in your pocket, and the sort we keep to show that you did. When a loan came in for deposit I clipped the left corner and filed both halves together.",
        "Thirty-one is still an active deposit number. I have left the return line empty in case the person entitled to fill it ever knocks.",
      ],
    },
    carbon: {
      orla: [
        "The blue-black sheet they put through a typewriter made five copies on a good day. Violet was the cheap stuff; it got on your cuffs after the damp came in.",
        "I can make out ‘person present’. I can't make that into permission for the booth. When you record a room, the machine is the only thing in it that hasn't got ears to cover.",
      ],
      may: [
        "Round the thumb I can read ‘at the table’. The little hook on the final e is my sister's. She always ended a word as if she were hanging up a cup.",
        "She meant that the table was to do the inviting. You can carry a kitchen chair across the street with one hand. The invitation is a heavier thing.",
      ],
      ivo: [
        "I can read the pressure underneath the thumb. ‘Holder receives tin and contents on deposit. Leave to reproduce reserved.’ We were given shelf room to provide, not a licence to sell listening time.",
        "That is my thumb by the way. I tried for half an hour to get the purple out before my wedding. In every photograph I have my left hand in my pocket.",
      ],
    },
  };
  const findings = [
    {
      id: "listen",
      witness: "orla",
      items: ["leader", "ticket"],
      label: "Hold a listening hour",
      basis: "Orla matched the listening spool to its sleeve.",
      discovery:
        "Put my blue leader alongside the clipped thirty-one and I can marry the cut to the sleeve. We have the listening copy. I made that copy for one supervised hour in Bell House, with the dining-room speech lifted out. I will bring my machine.",
      title: "An hour of crockery",
      body: [
        "We set Orla's machine on the long bench and let in six people at a time. Where a voice might have been there was a small clean join. The loudest sound in the room was a fork put down, taken up and put down again.",
        "A girl stayed after everybody else had gone. She had wanted her grandmother's voice. ‘Actually,’ she said, ‘she used to do that with her fork.’ We packed the listening copy by the light of the booth lamp.",
      ],
    },
    {
      id: "table",
      witness: "may",
      items: ["tally", "carbon"],
      label: "Call the supper table",
      basis: "May read the invitation against her seating tally.",
      discovery:
        "Now I have the sideways stroke and my sister's ‘at the table’ under one hand. That stroke is our invitation list: bring a key, set up supper again, ask the room before any listening. I'll put the stock on myself.",
      title: "The thirteenth saucer",
      body: [
        "May went up Moss Street with a saucer in a tea towel. By six she had a key, a bus token and a brass washer. The people who brought them made soup and set an empty chair by the door.",
        "They voted to keep the machine shut tonight. Instead each person told the table one sound they missed. A man did the squeak of the old hatch so well we all turned round to see what was for pudding. The invitation stays with the kitchen.",
      ],
    },
    {
      id: "return",
      witness: "ivo",
      items: ["ticket", "carbon"],
      label: "Return the deposit",
      basis: "Ivo joined the live deposit number to its reserved rights.",
      discovery:
        "I have now put the clipped ticket against this rider. The reserved rights belong to deposit 031. It can be returned to the Bell House trustees without assigning a single recorded voice. I have drawn one line through ‘contents’ and left room to initial it.",
      title: "One parcel collected",
      body: [
        "Ivo took his lunch at the returns window so the trustees could come when their shifts ended. They brought a pram to wheel the tin away. The young woman at the handle asked whether she ought to sign for the singing too.",
        "‘One parcel,’ he told her. He sanded her signature and let her take the blotter for a keepsake. The space on our shelf fits a man's hand exactly; the number stays there to say where the hand has been.",
      ],
    },
    {
      id: "hold",
      witness: null,
      items: [],
      label: "Keep the file open",
      basis: "Preserve the tin and leave the invitation unanswered.",
      title: "A space in the register",
      body: [
        "I unscrewed the booth speaker and put the four screws in a matchbox. The tin will stay in the dry cupboard. I have pencilled a line in the register that a later hand can rub away.",
        "At noon a child put a penny in the booth. When no voice came she knocked three times on the panel. From inside the cupboard I knocked three times back. She went off to find somebody else who would try it.",
      ],
    },
  ];
  return { witnesses, exhibits, replies, findings };
})();
if (typeof module !== "undefined") module.exports = Story;

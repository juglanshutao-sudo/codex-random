/* Authored bench plates. Orientations follow the question marks in reading order. */
const plates = [
  {name:"First light", rows:[".?.","?./","..?"], answer:"/\\/", mode:"exact"},
  {name:"Folded passage", rows:["?./?",".??.","?..\\"], answer:"/\\/\\/", mode:"exact"},
  {name:"Double refraction", rows:["?.?/.","??..?",".?..?",".?\\.."], answer:"///\\//\\/", mode:"exact"},
  {name:"Vanishing point", rows:["??","??"], answer:"/\\\\/", mode:"equivalent"}
];
if (typeof module !== "undefined") module.exports = plates;

export const guests=['Alma','Iris','Felix','Cleo','Jude','Milo'];
export const topics=['Ruby','Pearl'];
export const levels=[
  { id:'first-toast',title:'The First Toast',start:[0,1,2,3,4,5],
    directions:['...','+..','-.+','-+.','.++','++-'],sources:[1,4],
    goals:[{who:0,by:2},{who:5,by:2}],forbid:{who:3,topic:0} },
  { id:'after-dusk',title:'After Dusk',start:[0,1,2,3,4,5],
    directions:['...','---','.-+','+.+','-+-','++-'],sources:[2,3],
    goals:[{who:3,by:3},{who:0,by:3}],forbid:{who:4,topic:1} },
  { id:'last-course',title:'The Last Course',start:[0,1,2,3,4,5],
    directions:['...','+-+','--+','++.','--+','.+-'],sources:[4,5],
    goals:[{who:0,by:3},{who:4,by:3}],forbid:{who:2,topic:0} },
];

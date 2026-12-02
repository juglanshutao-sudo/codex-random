"use strict";
const Editions = [
  {id:"fork", title:"The fork", category:"Study 01", goal:"Clear five Basalt stones in one turn. Your first step can capture ahead or behind.", light:["d3"], dark:["c3","f3","g3","b2","f2"]},
  {id:"crossing", title:"Crosscurrent", category:"Study 02", goal:"Clear six stones in one turn. The longer first capture can leave a survivor.", light:["d3"], dark:["c3","f3","g3","g2","h5","d2"]},
  {id:"full", title:"The long board", category:"Full game", goal:"Capture every Basalt stone. A capture is compulsory whenever one is available."}
];
if (typeof module !== "undefined") module.exports = Editions;

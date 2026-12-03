(function(root){
  const make=(title,meter,bpm,initial,instructions,notes)=>({
    format:"support-score/1",title,meter,bpm,initial,bars:4,stride:1,instructions,
    events:notes.map(([lane,at,dur,dir="C",kind="move"],i)=>({id:"s"+(i+1),lane,at:String(at),dur:String(dur),dir,kind}))
  });
  const phrases=[
    make("斜线与回声",4,76,"R","面向舞台上方，从右脚承重开始。左脚用两拍向前，再让两脚交替走过斜线。",[
      ["LS",0,2,"F"],["RS",2,1,"FR"],["LS",3,1,"L"],
      ["RG",4,2,"FR"],["RS",6,2,"BR"],
      ["LS",8,2,"BL"],["RS",10,1,"B"],["LS",11,1,"FL"],
      ["RS",12,2,"C"],["LS",14,2,"C"],["RS",14,2,"C","hold"]
    ]),
    make("三拍潮汐",3,66,"L","从左脚承重开始。右脚向右滑入三拍，再用左腿向前画出一拍姿态，沿原路回来。",[
      ["RS",0,3,"R"],["LG",3,1,"F"],["LS",4,2,"L"],["RG",6,1,"B"],["RS",7,2,"FR"],
      ["LS",9,2,"BL"],["RS",11,1,"C"],["LS",11,1,"C","hold"]
    ]),
    make("半拍留白",4,88,"R","面向正前方。左脚和右脚各走半拍，再用三拍停住重量；第二小节起交替做姿态和落步。",[
      ["LS",0,"1/2","F"],["RS","1/2","1/2","F"],["RS",1,3,"C","hold"],
      ["LG",4,2,"L"],["LS",6,2,"L"],["RG",8,"3/2","FR"],["RS","19/2","3/2","R"],["LS",11,1,"C"],
      ["RS",12,2,"B"],["LS",14,1,"C"],["RS",15,1,"C"],["LS",15,1,"C","hold"]
    ])
  ];
  root.Phrases=phrases;
  if(typeof module!=="undefined") module.exports=phrases;
})(globalThis);

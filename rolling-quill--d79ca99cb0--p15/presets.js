(function(root){
  const editions=[
    {version:1,title:'潮间带',cycles:2,vertices:[[0,0],[18,1],[24,10],[12,22],[-3,15]],pens:[
      {at:[-11,33],ink:'#954527'},{at:[-8,31],ink:'#a75431'},{at:[-5,29],ink:'#a9613b'},
      {at:[-2,27],ink:'#426451'},{at:[1,25],ink:'#315541'},{at:[4,23],ink:'#294738'},{at:[7,21],ink:'#61745a'}]},
    {version:1,title:'折鹭',cycles:3,vertices:[[0,0],[14,0],[4,19]],pens:[
      {at:[20,20],ink:'#25465b'},{at:[16,19],ink:'#3b6675'},{at:[12,18],ink:'#627b81'},{at:[-3,8],ink:'#a34f2d'}]},
    {version:1,title:'红石回声',cycles:2,vertices:[[2,-4],[15,-1],[16,10],[3,13],[-6,7]],pens:[
      {at:[-16,-11],ink:'#833b38'},{at:[-12,-8],ink:'#a1473d'},{at:[-8,-5],ink:'#a65e47'},{at:[-4,-2],ink:'#59473a'}]},
    {version:1,title:'芦汀双色',cycles:2,vertices:[[0,0],[14,1],[20,9],[9,18],[-6,11]],pens:[
      {at:[-14,24],ink:'#a94c32'},{at:[-8,22],ink:'#2c594d'},
      {at:[-11,23],ink:'#a94c32'},{at:[-5,21],ink:'#2c594d'}],inkOrder:['#2c594d','#a94c32']}
  ];
  if(typeof module!=='undefined'&&module.exports) module.exports=editions;
  else root.QuillEditions=editions;
})(globalThis);

(function(host){
  const routes=[
    {pass:'++--..',fail:'+...-.'},
    {pass:'++.--..',fail:'+.....-'},
    {pass:'++..--..',fail:'++--++--'}
  ];
  if(typeof module!=='undefined')module.exports=routes;
  host.TeaRoutes=routes;
})(globalThis);

;(function (root) {
  const levels = [
    {name:'两声过廊', note:'让木廊先开口，再用铜廊把暗号送到尾拍。', slots:4, kernels:[[0,1],[0,2]], stock:[1,1], target:'111010'},
    {name:'折返的短句', note:'只留下两盏灯。留意木廊回来的那一拍，铜廊能把它翻灭。', slots:5, kernels:[[0,2],[0,1]], stock:[2,1], target:'0100001'},
    {name:'同拍入场', note:'结尾的敲击会越过谱架。两轨可以在同一拍一起敲。', slots:6, kernels:[[0,2],[0,3]], stock:[2,2], target:'101010001'},
    {name:'三重拱券', note:'一记木声会到达三次。让中段安静，留下最远的尾音。', slots:6, kernels:[[0,1,3],[0,2]], stock:[2,2], target:'001000001'},
    {name:'黑场起奏', note:'前四拍始终熄灯。你可能要在听见暗号之前就开始敲击。', slots:7, kernels:[[0,2,4],[0,1,3]], stock:[2,3], target:'00001000101'},
    {name:'末班谢幕', note:'十二拍只有四次亮灯。数清交错的三重回声，为空场留下最后一声。', slots:8, kernels:[[0,1,4],[0,2,3]], stock:[3,3], target:'001010001001'}
  ]
  if (typeof module !== 'undefined') module.exports = levels
  else root.EchoLevels = levels
})(globalThis)

import {pointName,xy} from './engine.mjs';

export const teams=['蓝队','橙队'];
export const effectNames={handoff:'换手',bounce:'反弹',goal:'进球',own:'乌龙',stuck:'受困'};
export function effect(before,after){
  return after.result?.reason ?? (before.turn===after.turn?'bounce':'handoff');
}
export function describe(before,after){
  const team=teams[before.turn], point=pointName(after.p);
  switch(effect(before,after)){
    case 'goal': return team+'把球送过'+point+'球门线，'+team+'获胜。';
    case 'own': return team+'将球送入己方'+point+'，乌龙球，'+teams[after.result.winner]+'获胜。';
    case 'stuck': return team+'走到 '+point+' 后无路可走，'+teams[after.result.winner]+'获胜。';
    case 'bounce': {
      const [x,y]=xy(after.p);
      const wall=y===0||y===8||((x===0||x===10)&&y!==4);
      return team+'落在'+(wall?'边线点 ':'已访点 ')+point+'，反弹，继续出球。';
    }
    default:return team+'落在新点 '+point+'，换'+teams[after.turn]+'出球。';
  }
}

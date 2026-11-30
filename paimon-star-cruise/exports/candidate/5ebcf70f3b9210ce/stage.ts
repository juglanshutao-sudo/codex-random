/// <reference types="genshin-ts" />
import { g } from 'genshin-ts/runtime/core'
import { SettlementStatus, UIControlGroupStatus } from 'genshin-ts/definitions/enum'
g.server({id:1073741825,name:"_GSTS_ElementFlightStage"})
.on('whenEntityIsCreated',(evt,f)=>{
  f.printString('EV_STAGE_READY');
  for(const player of f.getListOfPlayerEntitiesOnTheField()){
    f.modifyUiControlStatusWithinTheInterfaceLayout(player,1073741847n,UIControlGroupStatus.Off);
    f.modifyUiControlStatusWithinTheInterfaceLayout(player,1073741850n,UIControlGroupStatus.Off);
    f.modifyUiControlStatusWithinTheInterfaceLayout(player,1073741853n,UIControlGroupStatus.Off);
    f.modifyUiControlStatusWithinTheInterfaceLayout(player,1073741856n,UIControlGroupStatus.Off);
    f.modifyUiControlStatusWithinTheInterfaceLayout(player,1073741859n,UIControlGroupStatus.Off);
    f.modifyUiControlStatusWithinTheInterfaceLayout(player,1073741862n,UIControlGroupStatus.Off);
  }
})
.onSignal('EV_win',(evt,f)=>{
  f.printString('EV_win');
  for(const player of f.getListOfPlayerEntitiesOnTheField()){
    f.setPlayerSettlementSuccessStatus(player,SettlementStatus.Victory);
  }
  f.settleStage();
})
.onSignal('EV_lose',(evt,f)=>{
  f.printString('EV_lose');
  for(const player of f.getListOfPlayerEntitiesOnTheField()){
    f.setPlayerSettlementSuccessStatus(player,SettlementStatus.Defeat);
  }
  f.settleStage();
})

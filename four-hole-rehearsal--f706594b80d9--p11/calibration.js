/* 50 mm transverse/longitudinal witnesses, read from printed paper. */
(function(root){
 const target=50, tolerance=.25;
 const readable=n=>Number(n.toFixed(2));
 function assess(horizontal,vertical,current) {
   const invalid=(v,max)=>!Number.isFinite(v)||v<=0||v>max;
   if(invalid(horizontal,210)||invalid(vertical,297)||invalid(current,1000))
     return {state:'invalid',title:'检查输入',detail:'请填写大于零的毫米数和本次手动倍率。横尺上限 210 mm、纵尺上限 297 mm，倍率上限 1000%。'};
   const lo=target-tolerance,hi=target+tolerance;
   const measured='横 '+readable(horizontal)+' mm，纵 '+readable(vertical)+' mm。';
   if(horizontal>=lo&&horizontal<=hi&&vertical>=lo&&vertical<=hi)
     return {state:'pass',title:'两轴均在容差内',detail:measured+'按本次设置打印。裁下纸样前，再用直尺核对书册外框的宽、高。'};
   // Intersect allowable correction factors for both axes, using actual measured dimensions.
   const minFactor=lo/Math.min(horizontal,vertical),maxFactor=hi/Math.max(horizontal,vertical);
   if(minFactor>maxFactor+1e-12)
     return {state:'unequal',title:'横纵缩放不一致',detail:measured+'单个倍率无法让两轴同时落入容差。重新从端点中心测量，核对纸型、驱动的横纵拉伸与适应页面设置后重印。'};
   const minimum=Math.ceil(current*minFactor*10-1e-8), maximum=Math.floor(current*maxFactor*10+1e-8);
   if(minimum>maximum)
     return {state:'precision',title:'需要更细的倍率刻度',detail:measured+'按 0.1% 递增的倍率无法同时达到两轴容差。检查打印机设置后重印并复量。'};
   const best=Math.round(current*2*target/(horizontal+vertical)*10);
   const proposed=Math.min(maximum,Math.max(minimum,best))/10;
   if(proposed<=0||proposed>1000)
     return {state:'range',title:'重新核对单位与倍率',detail:measured+'计算值超出工作台可记录的倍率范围。请确认量的是 50 mm 标尺，并核对打印时实际填写的百分比。'};
   return {state:'adjust',percent:proposed,title:'下次试印 '+proposed+'%',detail:measured+'保持同一打印机、纸型和其他设置，手动输入新的绝对倍率。检查没有裁掉纸样，再印一张并复量两轴。'};
 }
 root.PunchCalibration={assess,target,tolerance};
 if(typeof module!=='undefined')module.exports=root.PunchCalibration;
})(globalThis);

export const deals = [
  ['南座的两张大牌','H',2,3,['S2 CQ HK','S7 S3 H9','CK CA H5','CJ HJ C6']],
  ['北座的入口','N',0,3,['H6 C6 C7','C9 CT H3','H9 S4 S8','S3 C2 H8']],
  ['两条回程路','N',0,3,['DA C9 S7','S4 CT HK','H7 C5 CJ','HJ S2 D5']],
  ['只争一墩','N',2,1,['D3 H5 C8','HQ SJ ST','D2 D9 CA','DA H6 HJ']],
  ['西家的缺门','H',2,3,['H3 HK D2','S9 S5 H2','C6 CJ D5','C3 SQ S6']],
  ['黑桃的回声','S',0,2,['SQ D5 D9','S6 D8 H8','D7 HT H7','DJ H4 D2']]
].map(([name,trump,leader,target,seats],i)=>({
  name, number:String(i+1).padStart(2,'0'), board:{hands:seats.map(h=>h.split(' ')),leader,trump,target}
}));

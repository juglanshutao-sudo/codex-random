/* Exhaust an independent three-die example before building the policy.
   Four private dice per pouch. One opposing die has already been inspected. */
for (const observed of [3,5]) {
  let hit=0,total=0;
  for(let a=1;a<=6;a++) for(let b=1;b<=6;b++) for(let c=1;c<=6;c++){
    const hand=[2,3,4,5,observed,a,b,c];
    hit+=hand.filter(face=>face===5).length>=3;
    total++;
  }
  console.log('At least 3 fives; opposing die',observed,':',hit,'/',total);
  if(hit!==(observed===5?91:16)) throw Error('example changed');
}

/* Original vector linocuts, drawn with paths and deterministic engraved marks. */
(function(){
const colors=[["#c68752","#f0cf8e"],["#749087","#d2d6a3"],["#c37b68","#eab99b"],["#a385a0","#ded0c1"],["#798d9b","#c8d6ce"],["#c59e55","#efdb94"]];
function shell(k){
 const [base,light]=colors[k%6];
 const ribs=Array.from({length:18},(_,i)=>{
   const a=(-2.58+i*.22), x=50+Math.cos(a)*27,y=34+Math.sin(a)*24;
   const b=a-.18, xx=50+Math.cos(b)*19,yy=34+Math.sin(b)*16;
   return '<path d="M'+x.toFixed(2)+' '+y.toFixed(2)+' Q'+(x*.6+xx*.4-2).toFixed(2)+' '+(y*.6+yy*.4+1).toFixed(2)+' '+xx.toFixed(2)+' '+yy.toFixed(2)+'"/>';
 }).join("");
 const marks=Array.from({length:22},(_,i)=>{
   const x=36+(i*13%23),y=19+(i*7%22);return '<path d="M'+x+' '+y+'l1 -.6"/>';
 }).join("");
 return `<path fill="${base}" d="M15 44Q22 39 24 30Q27 16 37 11Q53 3 66 11Q79 20 79 38Q80 49 69 56Q57 61 43 56Q32 53 21 53L9 55Q7 53 15 44Z"/>
 <path fill="${light}" d="M11 53Q29 49 33 44Q27 39 31 27Q35 13 49 10Q31 12 25 29Q23 43 11 53Z"/>
 <path fill="none" d="M77 39Q73 53 58 54Q45 55 39 46Q32 36 38 27Q44 17 54 18Q68 19 69 31Q70 41 61 44Q51 49 46 40Q42 31 49 27Q57 23 61 30Q65 37 57 39Q52 40 52 35Q52 32 55 32" stroke-width="2.3"/>
 <g stroke-width=".85" opacity=".74" fill="none">${ribs}${marks}<path d="M16 50l8-4m-4 4 7-4m-1 3 4-2m37-34 2 4m-1 1 3 3"/></g>`;
}
function crab(k, shellId=k){
 const ruby=["#cb6852","#d18359","#bc654e","#ce7658","#b96f51","#bf7e60"][k];
 return `<svg aria-hidden="true" class="crab ill" viewBox="0 0 114 78" fill="none" stroke="#323e37" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round">
 <g fill="${ruby}"><path d="M80 48Q89 47 92 54L99 65l-4 2-9-11-10-2z"/><path d="M57 48l-13 8-9 9-9 1 5-4 9-13 12-5z"/><path d="M63 50l-8 11-4 11-5-3 3-13 7-9z"/></g>
 ${shell(shellId)}
 <path fill="${ruby}" d="M71 45Q77 40 83 42Q91 45 91 53L86 59Q78 60 69 53L62 53Q67 50 71 45Z"/>
 <g fill="${ruby}"><path d="M76 53l-9 11-4 9-5-1 4-13 7-9Z"/><path d="M80 55l-2 11 2 7-4 2-4-8 2-12Z"/><path d="M84 54l6 9 8 4-1 4-11-4-9-10Z"/><path d="M89 51l6-2q1-7 8-10l-2 6 7-2q-1 8-10 12l-8 2Z"/></g>
 <path d="M77 46q-2-4-1-10m7 10 2-10m1 10q8-10 17-12m-14 15q9-7 18-7" stroke-width="1.35"/>
 <g fill="#273a32"><circle cx="76" cy="35" r="2.4"/><circle cx="85" cy="35" r="2.5"/></g>
 <g stroke="#733e32" stroke-width=".95"><path d="m63 60 3 2m-5 1 3 2m12-6 3 1m-4 3 3 1m9-1 2-2m2 5 2-2m6-14 3-2m-56 4 3 2"/><path d="M73 49l2-1m2 2 1-1m4 3 1-1m0-4 2-1m3 7 2-2"/></g></svg>`;
}
function empty(k=0){return `<svg aria-hidden="true" class="shell ill" viewBox="6 3 78 61" fill="none" stroke="#34483e" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round">${shell(k)}</svg>`}
const wave='<svg viewBox="0 0 38 29" fill="none" aria-hidden="true"><g stroke="currentColor" stroke-width="2.3" stroke-linecap="round"><path d="M2 12q4 4 9 0t9 0 9 0 7 0M2 18q4 4 9 0t9 0 9 0 7 0M3 24q4 4 9 0t9 0 9 0 6 0"/><path d="M7 9a8 8 0 0 1 15-2M14 1V0m-10 6-1-1m22-1 2-1"/></g></svg>';
window.Art={crab,empty,wave};
})();

/* Shared numerical core, usable as a classic browser script or as CommonJS. */
const StepLab = (() => {
  "use strict";
  const graphs = {
    square: [
      [["z","input"],["z × z","mul",0,0]],
      [["z","input"],["conj(z)","conj",0],["z × conj(z)","mul",0,1]]],
    absolute: [
      [["z","input"],["Re(z) < 0 ? −z : z","branch",0]],
      [["z","input"],["abs(z)","abs",0]]],
    exponential: [
      [["z","input"],["4z","scale",0],["exp(4z)","exp",1]],
      [["z","input"],["Re(z)","real",0],["4 Re(z)","scale",1],["exp(4 Re(z))","exp",2]]]
  };
  const squareGraph=graphs.square[0];
  const perturb=[["z","input"],["z × z","mul",0,0],["conj(z)","conj",0],["z − conj(z)","sub",0,2]];
  graphs.tilted=[squareGraph,[...perturb,["(z − conj(z))/2","half",3],["α × (z − conj(z))/2","alpha",4],["z² + 修正项","add",1,5]]];
  graphs.invisible=[squareGraph,[...perturb,["(z − conj(z))²","mul",3,3],["α × (z − conj(z))²","alpha",4],["z² + 修正项","add",1,5]]];
  const notes={sub:"实部、虚部分别相减。",half:"各分量直接除以二。",alpha:"将两个分量乘以本次 α。",add:"实部、虚部分别相加。",input:"输入虚部为 h。",mul:"虚部等于 aᵣ bᵢ + aᵢ bᵣ。",conj:"共轭翻转虚部的符号。",branch:"取实部所在一侧的 ±z。实轴在原点有尖点。",abs:"模长 hypot(Re, Im) 输出实数。",scale:"实部与虚部都乘以 4。",real:"实投影丢弃虚部。",exp:"输出虚部为 exp(Re) × sin(Im)。"};
  function evaluate(graph, x, h, q, alpha) {
    const nodes=[];
    for(const [label,op,...parents] of graph){
      const input=parents.map(index=>nodes[index]);
      let a=input[0]?.re ?? x, b=input[0]?.im ?? h;
      let terms=null;
      const causes=[];
      switch(op){
        case "input": break;
        case "mul": {
          const c=input[1].re,d=input[1].im;
          const left=q(a*d),right=q(b*c);
          terms={left_unrounded:a*d,right_unrounded:b*c,left,right};
          if((a!==0&&d!==0&&left===0)||(b!==0&&c!==0&&right===0))causes.push("product_underflow");
          if(input[1].op==="conj"&&input[1].parents[0]===parents[0])causes.push("conjugate_pair");
          if(left!==0&&left===-right)causes.push("opposite_terms_cancel");
          if(a===0&&c===0&&(b!==0||d!==0))causes.push("zero_linear_term");
          [a,b]=[q(a*c)-q(b*d),left+right];
          break;
        }
        case "sub": a-=input[1].re;b-=input[1].im;break;
        case "half": a/=2;b/=2;break;
        case "alpha": a*=alpha;b*=alpha;break;
        case "add": a+=input[1].re;b+=input[1].im;break;
        case "conj": b=-b;causes.push("conjugate_sign");break;
        case "branch": if(a<0){a=-a;b=-b;} break;
        case "abs": a=Math.hypot(a,b);b=0;causes.push("real_modulus");break;
        case "real": b=0;causes.push("real_projection");break;
        case "scale": a=4*a;b=4*b;break;
        case "exp": {
          const size=q(Math.exp(a));
          [a,b]=[size*q(Math.cos(b)),size*q(Math.sin(b))];break;
        }
        default: throw Error("Unknown operation "+op);
      }
      a=q(a);b=q(b);
      nodes.push({label,op,parents,re:a,im:b,terms,causes,lost:input.some(s=>s.im!==0)&&b===0,note:notes[op]});
    }
    return nodes;
  }
  function relativeError(estimate, truth) {
    if (truth === null || truth === 0) return null;
    const numerator = Math.abs(estimate - truth);
    const denominator = Math.abs(truth);
    const ratio = numerator / denominator;
    if (Number.isFinite(ratio)) return ratio;
    // Keep a JSON- and CSV-readable magnitude beyond the largest binary64 value.
    const [a, ae] = numerator.toExponential(16).split("e").map(Number);
    const [b, be] = denominator.toExponential(16).split("e").map(Number);
    const [mantissa, offset] = (a/b).toExponential(12).split("e");
    return mantissa + "e+" + (ae - be + Number(offset));
  }
  function ranges(rows,field,t,relative=false){
    const runs=[];
    if(t===null || (relative && t===0))return runs;
    const tol=1e-12*(relative?Math.abs(t):Math.max(1,Math.abs(t)));
    let start=null,anchor=0;
    function end(k){if(start!==null && k-start+1>=3)runs.push([start,k]);start=null;}
    for(const r of rows){
      const v=r[field];
      if(Math.abs(v-t)<=tol){end(r.k-1);continue;}
      if(start!==null && Math.abs(v-anchor)>tol)end(r.k-1);
      if(start===null){start=r.k;anchor=v;}
    }
    end(rows[rows.length-1].k);
    return runs;
  }
  function directional(graph,x,y,alpha){
    const d=2**-10;
    const f=(a,b)=>evaluate(graph,a,b,Number,alpha).at(-1);
    const left=f(x-d,y),right=f(x+d,y),low=f(x,y-d),high=f(x,y+d);
    const dx=[(right.re-left.re)/(2*d),(right.im-left.im)/(2*d)];
    const di=[(high.im-low.im)/(2*d),-(high.re-low.re)/(2*d)];
    return {y,delta:d,dx,di,gap:Math.hypot(dx[0]-di[0],dx[1]-di[1])};
  }
  function run(name="square",x=2,precision="binary64",alpha=1){
    if(!Object.hasOwn(graphs,name))throw Error("无此表达式");
    if(!Number.isFinite(x)||Math.abs(x)>8)throw Error("x 必须是 −8 至 8 的有限数");
    if(!["binary64","binary32"].includes(precision))throw Error("精度应是 binary32 或 binary64");
    const q=precision==="binary32"?Math.fround:Number;
    const extra=name==="tilted"||name==="invisible";
    if(!Number.isFinite(alpha)||Math.abs(alpha)>8)throw Error("α 必须是 −8 至 8 的有限数");
    const coefficient=q(alpha), at=q(x);
    const truth=(name==="square"||extra)?2*at:name==="absolute"?(at===0?null:Math.sign(at)):4*Math.exp(4*at);
    const rows=[];
    for(let k=2;k<=30;k++){
      // Parse a decimal power, matching decimal input conversion in other languages.
      const h=q(Number("1e-"+k)), left=q(at-h),right=q(at+h);
      const row={case:name,precision,x_requested:x,x:at,alpha:extra?coefficient:null,k,h,truth,x_left:left,x_right:right,dx_minus:at-left,dx_plus:right-at};
      const traces={};
      for(const [i,arm] of ["a","b"].entries()){
        const g=graphs[name][i];
        const nodes=evaluate(g,at,h,q,coefficient);
        const fm=evaluate(g,left,0,q,coefficient).at(-1).re, fp=evaluate(g,right,0,q,coefficient).at(-1).re;
        const cs=q(nodes.at(-1).im/h), central=q(q(fp-fm)/q(2*h));
        for(const [field,value] of Object.entries({fminus:fm,fplus:fp,cs,central,
          cs_error:truth===null?null:Math.abs(cs-truth),central_error:truth===null?null:Math.abs(central-truth),
          cs_relative:relativeError(cs, truth),
          central_relative:relativeError(central, truth)}))row[field+"_"+arm]=value;
        traces[arm]=nodes;
      }
      row.traces=traces;rows.push(row);
    }
    return {case:name,precision,alpha:extra?coefficient:null,
      directional:extra?[0,0.125].map(y=>directional(graphs[name][1],at,y,coefficient)):[],
      x_requested:x,x:at,truth,rows,relative_state:truth===null?"no_derivative":truth===0?"zero_reference":"defined",
      relative_stable:{a:ranges(rows,"cs_a",truth,true),b:ranges(rows,"cs_b",truth,true)},stable:{a:ranges(rows,"cs_a",truth),b:ranges(rows,"cs_b",truth)}};
  }
  function csv(results){
    const out=[];
    for(const result of results)for(const row of result.rows){
      const keys=Object.keys(row).filter(k=>k!=="traces");
      if(!out.length)out.push(keys.join(","));
      out.push(keys.map(k=>row[k]===null?"":String(row[k])).join(","));
    }
    return out.join("\n")+"\n";
  }
  function matrix(){return ["square","absolute","exponential"].flatMap(c=>[-2,0,2].flatMap(x=>["binary64","binary32"].map(p=>run(c,x,p))));}
  function alphaStudy(){
    return ["tilted","invisible"].flatMap(c=>[-2,0,2].flatMap(x=>["binary64","binary32"].flatMap(p=>[-4,-1,0,1,4].map(a=>run(c,x,p,a)))));
  }
  return {run,csv,matrix,alphaStudy};
})();
if(typeof module!=="undefined" && module.exports)module.exports=StepLab;

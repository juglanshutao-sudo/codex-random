/* Understory Columns. All strings read from crown to root. */
const Rules = (() => {
  const cells = Array.from({length:25},(_,i)=>i).filter(i => i % 2 === 0);
  const dirs = [[1,1],[1,-1],[-1,1],[-1,-1]];
  const sideName = {F:'Fern',A:'Amber'};
  const other = s => s === 'F' ? 'A' : 'F';
  const coord = i => 'ABCDE'[i%5] + (5-Math.floor(i/5));
  const index = s => 'ABCDE'.indexOf(s[0]) + (5-Number(s[1]))*5;
  const key = (b,s) => s + '/' + b.join('.');
  function offset(i,dx,dy){
    const x=i%5+dx,y=Math.floor(i/5)+dy;
    return x>=0&&x<5&&y>=0&&y<5? x+5*y:-1;
  }
  function jumps(b,from,used){
    const result=[];
    for(const [dx,dy] of dirs){
      const over=offset(from,dx,dy),to=offset(from,2*dx,2*dy);
      if(to>=0 && !b[to] && b[over] && b[over][0]!==b[from][0] && !used.includes(over)) result.push(to);
    }
    return result;
  }
  function step(b,from,to){
    const n=b.slice(),isJump=Math.abs(from%5-to%5)===2;
    n[to]=n[from];n[from]='';
    if(isJump){
      const over=(from+to)/2;
      n[to]+=n[over][0];n[over]=n[over].slice(1);
    }
    return n;
  }
  function legal(b,s){
    const captures=[],quiet=[];
    function extend(pos,path,used){
      const from=path.at(-1),next=jumps(pos,from,used);
      if(!next.length && used.length) captures.push(path);
      for(const to of next) extend(step(pos,from,to),[...path,to],[...used,(from+to)/2]);
    }
    for(const from of cells.filter(i=>b[i][0]===s)){
      extend(b,[from],[]);
      for(const [dx,dy] of dirs){
        const to=offset(from,dx,dy);
        if(to>=0&&!b[to]) quiet.push([from,to]);
      }
    }
    return captures.length?captures:quiet;
  }
  const apply=(b,path)=>path.slice(1).reduce((pos,to,k)=>step(pos,path[k],to),b);
  function arrangement(map){
    const b=Array(25).fill('');
    for(const [square,stack] of Object.entries(map)) b[index(square)]=stack;
    return b;
  }
  const start=arrangement({A5:'A',C5:'A',E5:'A',B4:'A',D4:'A',A1:'F',C1:'F',E1:'F',B2:'F',D2:'F'});
  function result(b,s,seen){
    if(!legal(b,s).length) return other(s);
    if((seen.get(key(b,s))||0)>=3) return 'draw';
    return '';
  }
  function score(b,s){
    let value=0;
    for(const i of cells){
      if(!b[i])continue;
      const sign=b[i][0]===s?1:-1;
      value+=sign*(12 + (i===12?2:0) + Math.min(3,b[i].length-1));
    }
    return value;
  }
  function choice(b,s,seen,depth=3){
    function search(pos,actor,left,lo,hi){
      const moves=legal(pos,actor);
      if(!moves.length)return -1000-left;
      if(seen.get(key(pos,actor))>=3)return 0;
      if(!left)return score(pos,actor);
      let best=-Infinity;
      for(const m of moves){
        const next=apply(pos,m),k=key(next,other(actor)),count=seen.get(k)||0;
        seen.set(k,count+1);
        best=Math.max(best,-search(next,other(actor),left-1,-hi,-lo));
        if(count)seen.set(k,count);else seen.delete(k);
        lo=Math.max(lo,best);if(lo>=hi)break;
      }
      return best;
    }
    let best=-Infinity,move=null;
    for(const m of legal(b,s)){
      const next=apply(b,m),k=key(next,other(s)),count=seen.get(k)||0;
      seen.set(k,count+1);
      const value=-search(next,other(s),depth-1,-Infinity,Infinity);
      if(count)seen.set(k,count);else seen.delete(k);
      if(value>best){best=value;move=m;}
    }
    return move;
  }
  return {cells,coord,index,key,legal,step,apply,arrangement,start,other,sideName,result,choice};
})();
if(typeof module!=='undefined')module.exports=Rules;

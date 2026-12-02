"""Exhaustive independent test of offered anchors and complete pinned paths."""
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
from risk import VOCAB, anchors, legal

ROOT = Path(__file__).resolve().parents[1]


def verify():
    entries = []
    measures = {r: {"solvable":0, "extra_choices":0} for r in (50, 100)}
    for words in product(VOCAB, repeat=3):
        for length in (2, 3):
            for name in map("".join, product("ab", repeat=length)):
                for rule in (50, 100):
                    opts = [set() for _ in name]
                    for idx in combinations(range(len(words)),len(name)):
                        possible = [anchors(words[i],c,i) for i,c in zip(idx,name)]
                        for path in product(*possible):
                            if legal(words,path,rule):
                                for row, (i, j) in zip(opts, path):
                                    row.add((i+1,j+1))
                    entries.append([" ".join(words),name,rule,[sorted(o) for o in opts]])
                    if opts[0]:
                        measures[rule]["solvable"] += 1
                        measures[rule]["extra_choices"] += sum(len(o)-1 for o in opts)
    script = """
    const engine=require('./engine'), assert=require('node:assert/strict');
    let chosen=0, rows=0, rejected=0;
    for(const [s,n,r,expected] of JSON.parse(require('fs').readFileSync(0,'utf8'))){
      const d=engine.prepare(s,n);
      for(const [i,exp] of expected.entries()){
        rows++;
        const opts=engine.choices(d,r,i+1);
        assert.deepEqual(opts.map(p=>[p.word,p.character]),exp);
        for(const p of opts){
          chosen++;
          const poem=engine.compose(d,r,2,p);
          assert.equal(poem.lines[i].word,p.word);
          assert.equal(poem.lines[i].offset+1,p.character);
          for(let j=1;j<poem.lines.length;j++){
            const l=poem.lines[j],prev=poem.lines[j-1],gap=prev.after+l.before;
            assert(!gap.includes(l.mark.toLowerCase()));
            if(r===100)assert(!gap.includes(prev.mark.toLowerCase()));
          }
        }
        for(let k=0;k<d.words.length;k++){
          for(let pos=0;pos<d.words[k].text.length;pos++){
            if(d.words[k].text[pos]!==n[i] || exp.some(([w,j])=>w===k+1 && j===pos+1))continue;
            rejected++;
            assert(!engine.compose(d,r,0,{line:i+1,word:k+1,character:pos+1}).lines);
          }
        }
      }
    }
    console.log(JSON.stringify({rows,chosen,rejected}));
    """
    proc=subprocess.run(["node","-e",script],cwd=ROOT,text=True,capture_output=True,input=json.dumps(entries))
    if proc.returncode: raise AssertionError(proc.stderr)
    return {"cases":len(entries),"by_rule":measures,**json.loads(proc.stdout)}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))

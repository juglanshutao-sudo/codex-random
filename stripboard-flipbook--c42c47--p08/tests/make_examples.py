"""Rebuild examples into a fresh directory. No external packages."""
import json, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
def pin(x,y,n):return {'at':[x,y],'net':n}
def part(i,v,*pins):return {'id':i,'value':v,'pins':list(pins)}
def wire(i,a,b):return {'id':i,'a':a,'b':b}
board=dict(format='stripbook/1',name='双路无源混音器',cols=16,rows=9,pitch=2.54,strips=[[y,0,15] for y in range(9)],traces=[],refs=[[0,0],[14,7]],cuts=[[8,1],[9,7]],parts=[
part('R1','10 kΩ',pin(3,1,'IN A'),pin(3,4,'MIX')),
part('R2','10 kΩ',pin(11,1,'IN B'),pin(11,4,'MIX')),
part('R3','100 kΩ',pin(8,4,'MIX'),pin(8,7,'GND')),
part('J1','输入 A',pin(1,1,'IN A')),part('J2','输入 B',pin(14,7,'IN B')),
part('J3','输出',pin(14,6,'MIX')),part('J4','地',pin(2,7,'GND')),part('TP1','混音测试点',pin(1,2,'MIX'))],wires=[
wire('W1',[13,4],[12,6]),wire('W2',[6,6],[6,2]),wire('W3',[12,1],[12,7])])
# Keep the second registration hole unoccupied, away from the geometric diagonal.
board['refs'][1]=[13,8]
fault=json.loads(json.dumps(board))
fault.update(name='混音器 · 三处错接',cuts=[])
fault['wires'].append(wire('W4',[4,2],[5,7]))
src=(root/'sources/arduinoMega2560protoShield.per').read_text()
native=json.loads(src[src.index('{'):])['Board']
pads=[(s['X1'],s['Y1']) for s in native['Strips'] if 6<=s['X1']<=10 and 1<=s['Y1']<=3]
def norm(x,y):return [x-6,y-1]
traces=[]
for s in native['Segments']:
 a=(s['X1_1000']/1000,s['Y1_1000']/1000)
 b=(s['X2_1000']/1000,s['Y2_1000']/1000)
 if a in pads and b in pads:traces.append([norm(*map(int,a)),norm(*map(int,b))])
mega=dict(format='stripbook/1',name='Mega 2560 · 扇出选段',cols=5,rows=3,pitch=2.54,strips=[[y-1,x-6,x-6] for x,y in pads],traces=traces,refs=[[1,0],[4,2]],cuts=[],parts=[],wires=[])
for i,(a,b) in enumerate(traces,1):mega['parts'] += [part('T'+str(i)+'a','校验端',pin(*a,'T'+str(i))),part('T'+str(i)+'b','校验端',pin(*b,'T'+str(i)))]
for name,b in [('mixer',board),('three-faults',fault),('mega-segment',mega)]:
 with (out/(name+'.json')).open('x') as f:json.dump(b,f,ensure_ascii=False,indent=2)
with (out/'builtins.js').open('x') as f:f.write('globalThis.boards='+json.dumps([board,fault,mega],ensure_ascii=False)+';\n')

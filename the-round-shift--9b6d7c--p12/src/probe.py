"""V0 independent movement test with an intentionally broken phase counterexample."""
import json, math
from PIL import Image, ImageDraw
from motion import CUTS,FPS,ROOT,angle,camera,shot_at,validate

validate()
records = []
sheet = Image.new('RGB', (720, 324), '#151c29')
d = ImageDraw.Draw(sheet)
for row,cut in enumerate(CUTS):
    values=[]
    for col, f in enumerate(range(cut-2,cut+2)):
        t=f/FPS
        x,y,r = camera(shot_at(t),t)
        a=angle(t)
        values.append([x,y,r,math.degrees(a)])
        u,v=col*180+90+(x-values[0][0])*.7,row*108+54+(y-values[0][1])*.7
        d.rectangle([col*180,row*108,col*180+178,row*108+106],fill='#30334d' if col<2 else '#603f39')
        d.ellipse([u-39,v-39,u+39,v+39],outline='#7bd3ac',width=2)
        d.line([u,v,u+37*math.cos(a),v+37*math.sin(a)], fill='#ff714d',width=4)
        d.text((col*180+4,row*108+4),str(f),fill='white')
    d1=[b-a for a,b in zip(values[0],values[1])]
    d2=[b-a for a,b in zip(values[1],values[2])]
    err=max(abs(b-a) for a,b in zip(d1,d2))
    assert err < .1
    broken_angle_residual=abs(d2[3]+25-d1[3])
    assert broken_angle_residual>24
    records.append(dict(cut=cut,frames=values,maximum_velocity_residual=err,
                        intentional_25deg_phase_error=broken_angle_residual))
sheet.save(ROOT/'evidence/v0/contact.png')
(ROOT/'evidence/v0/probe.json').write_text(json.dumps(records,indent=2)+'\n')
print('Three ideal trajectory bridges passed. Three deliberately shifted markers failed.')

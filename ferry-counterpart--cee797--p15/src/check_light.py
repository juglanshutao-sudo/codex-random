"""Compare recorded V2 and V3 uncaptioned proofs at 4 px/mm, after permutation."""
import json
from pathlib import Path
from PIL import Image
import numpy as np
def panel(directory):
    keys=json.loads((directory/'answer-key.json').read_text())['order']
    pair=Image.open(directory/'blind-diptych.png').convert('RGB')
    assert pair.size==(1234,712)
    return {k['edition']:np.asarray(pair.crop((x,0,x+608,712))).astype(int) for k,x in zip(keys,[0,626])}
def analyze(directory):
    a=panel(directory)
    d=a['暮汐'];m=a['晨潮'];yy,xx=np.mgrid[:712,:608]/4
    def active(im,mask,test):return round(float((test(im)&mask).sum()/mask.sum()),5)
    def gold(im):return (im[:,:,0]>214)&(im[:,:,1]>168)&(im[:,:,2]<155)
    def silver(im):return (im[:,:,0]>148)&(im[:,:,1]>151)&(im[:,:,2]<189)
    def copper(im):return (im[:,:,0]-im[:,:,1]>58)&(im[:,:,0]>150)
    disc=(xx-42)**2+(yy-25)**2 < 13.75**2
    windows=(xx>126)&(xx<140)&(yy>70)&(yy<76)
    river=(abs(xx-(41.6-8*(yy-97)/79))<8)&(yy>148)&(yy<172)
    controls= [(8,155),(15,48),(75,76)]
    return {'morning_disc_copper_fraction':active(m,disc,copper),'evening_right_house_gold_fraction':active(d,windows,gold),
            'morning_tail_reflection_silver_fraction':active(m,river,silver),
            'outside_motif_samples_morning':[m[int(y*4),int(x*4)].tolist() for x,y in controls]}
v2=analyze(Path('evidence/v2'));v3=analyze(Path('evidence'))
assert v3['morning_disc_copper_fraction']>v2['morning_disc_copper_fraction']+.7
assert v3['evening_right_house_gold_fraction']>v2['evening_right_house_gold_fraction']+.03
assert v3['morning_tail_reflection_silver_fraction']>v2['morning_tail_reflection_silver_fraction']+.02
assert v3['outside_motif_samples_morning']==v2['outside_motif_samples_morning']
Path('evidence/light-check.json').write_text(json.dumps({'V2':v2,'V3':v3},indent=2)+'\n')

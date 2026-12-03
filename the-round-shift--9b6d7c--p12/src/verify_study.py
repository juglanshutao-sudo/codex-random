"""Independently compare reel pixels with H.264 master frames and check all three bridges."""
import csv, json, subprocess
import numpy as np
from PIL import Image,ImageDraw
from motion import ROOT,FPS,CUTS
from study import CHAPTERS,PORTRAITS,OUT,EVIDENCE,WIDTH,HEIGHT
from verify import MOVIE,sample,command

def mae(a,b):
    return float(np.abs(np.asarray(a,dtype=float)-np.asarray(b,dtype=float)).mean())

def main():
    metadata=json.loads(command('ffprobe','-v','error','-count_frames','-show_entries',
                       'stream=codec_name,codec_type,width,height,avg_frame_rate,nb_read_frames,duration',
                       '-of','json',OUT))['streams']
    assert len(metadata)==1
    video=metadata[0]
    assert (video['width'],video['height'],video['avg_frame_rate'],video['nb_read_frames'],float(video['duration']))==(360,640,'24/1','576',24)
    command('ffmpeg','-v','error','-xerror','-threads','2','-i',OUT,'-f','null','-')
    with (EVIDENCE/'frame-map.csv').open() as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==576
    expected=[]
    for cut in CUTS:expected.extend(n for n in range(cut-24,cut+24) for _ in range(3))
    expected.extend([1332]*144)
    assert [(int(row['study_frame']),int(row['feature_frame'])) for row in rows]==list(enumerate(expected))
    picks=[26,69,70,71,72,73,74,213,214,215,216,217,218,357,358,359,360,361,362,534]
    expr='+'.join(f'eq(n,{i})' for i in picks)
    raw=command('ffmpeg','-v','error','-threads','2','-i',OUT,'-filter_threads','1','-vf',f"select='{expr}'",
                '-fps_mode','vfr','-f','rawvideo','-threads','1','-pix_fmt','rgb24','-')
    actual=dict(zip(picks,(Image.fromarray(a) for a in np.frombuffer(raw,np.uint8).reshape(-1,HEIGHT,WIDTH,3))))
    master={i:Image.fromarray(a) for i,a in sample(MOVIE,sorted({expected[i] for i in picks})).items()}
    measures=[]
    for i,pic in actual.items():
        original=master[expected[i]]
        wide=mae(pic.crop((0,119,360,321)),original.resize((360,202),Image.Resampling.LANCZOS))
        assert wide<5,(i,wide)
        r={'study_frame':i,'feature_frame':expected[i],'wide_panel_mae':wide}
        if i<432:
            cx,cy,rad=CHAPTERS[i//144][3]
            want=original.crop((cx-rad,cy-rad,cx+rad,cy+rad)).resize((212,212),Image.Resampling.LANCZOS)
            score=mae(pic.crop((15,354,227,566)),want)
            assert score<5,(i,score)
            r['detail_panel_mae']=score
        else:
            errs=[]
            for j,(_,box) in enumerate(PORTRAITS):
                x=14+(j%2)*170;y=359+(j//2)*129
                target=original.crop(box).resize((91,91),Image.Resampling.LANCZOS)
                errs.append(mae(pic.crop((x,y,x+91,y+91)),target))
            assert max(errs)<5,errs
            r['four_portrait_mae']=errs
        measures.append(r)
    for cut in [72,216,360]:
        before=actual[cut-1].crop((0,119,360,321))
        after=actual[cut].crop((0,119,360,321))
        assert mae(before,after)>18
    evidence={'streams':metadata,'decoded_sample_errors':measures}
    (EVIDENCE/'source-check.json').write_text(json.dumps(evidence,indent=2)+'\n')
    actual[534].save(EVIDENCE/'portrait-ending.png')
    sheet=Image.new('RGB',(720,680),'#1f2934');draw=ImageDraw.Draw(sheet)
    for j,i in enumerate([69,72,213,216,357,360,534]):
        x=j%4*180;y=j//4*340
        sheet.paste(actual[i].resize((180,320),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+5,y+324),f'{i/24:.3f}s / F{expected[i]}',fill='#e7cfaa')
    sheet.save(EVIDENCE/'portrait-contacts.jpg',quality=92)
    print(f'{len(rows)} mapped frames; {len(measures)} decoded comparisons; three cuts and four same-frame portraits verified.')

if __name__=='__main__':main()

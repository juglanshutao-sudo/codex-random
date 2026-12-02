#!/usr/bin/env python3
"""Render a score to a loop, contact sheet(s) and frame manifest."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw

from artwork import COLORS, Poster, font
from mechanism import Score


def ticks(index, fps):
    return (100*index+fps//2)//fps


def selected(art):
    # Give every cue a row of approach, partial reveal, hold and withdrawal.
    frames = art.frames
    result = []
    for cue in range(frames[-1].cue+1):
        states = [f for f in frames if f.cue == cue]
        opening = [f for f in states if f.phase == "opening"]
        hold = [f for f in states if f.phase == "hold"]
        closing = [f for f in states if f.phase == "closing"]
        cap = art.rig.spread(art.rig.pose(art.score.cues[cue].peak))
        def partial(pool, fraction):
            return min(pool, key=lambda f: abs(art.rig.spread(art.rig.pose(f.aperture))/cap-fraction))
        result.extend(f.index for f in (opening[0], partial(opening,.53), hold[len(hold)//2],
                                        partial(closing,.66), closing[-1]))
    return result


def sheet(art, indexes, path, heading, thumb=282):
    col = COLORS[art.score.palette]
    gutter, cols = 10, 5 if heading == "CONTACT SHEET" else 4
    h = round(thumb*2/3)
    rows = (len(indexes)+cols-1)//cols
    sw = 2*24+cols*thumb+(cols-1)*gutter
    tile_h = h+35
    paper = col["paper"]
    img = Image.new("RGB",(sw,85+rows*tile_h+16),paper)
    pen = ImageDraw.Draw(img)
    pen.text((24,14),art.score.title,font=font(art.faces[art.score.title],26),fill=col["ink"])
    pen.text((sw-24,27),heading,font=font("mono",14),fill=col["ink"],anchor="rm")
    pen.line((24,61,sw-24,61),fill=col["rule"])
    for cell, (i, picture) in enumerate(indexes):
        x = 24+(cell%cols)*(thumb+gutter)
        y = 76+(cell//cols)*tile_h
        thumb_img = picture.convert("RGB").resize((thumb,h),Image.Resampling.LANCZOS)
        img.paste(thumb_img,(x,y))
        pen.rectangle((x,y,x+thumb-1,y+h-1),outline=col["rule"])
        f = art.frames[i]
        pen.text((x+1,y+h+6),f"F{i:03}  {ticks(i,art.score.fps)/100:.2f}s  {f.phase.upper()}",
                 font=font("mono",12), fill=col["ink"])
    img.save(path)


def export(score, destination, width, all_frames=False, override=None, layers=False, proof=None):
    if destination.exists():
        raise ValueError(f"{destination} already exists; choose a fresh output directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    art = Poster(score,width,override)
    with TemporaryDirectory(dir=destination.parent, prefix=".umbrella-") as tmp:
        stage = Path(tmp)/"render"
        stage.mkdir()
        if proof is not None:
            if not 0 <= proof < len(art.frames):
                raise ValueError(f"proof frame must be between 0 and {len(art.frames)-1}")
            fr = art.frames[proof]
            art.draw(fr).save(stage/"proof.png")
            art.type_layer(fr).save(stage/"type.png")
            stage.rename(destination)
            return {"proof_frame": proof}
        if layers:
            (stage/"type").mkdir()
        images = []
        entries = []
        durations = []
        for f in art.frames:
            rgb = art.draw(f)
            if layers:
                art.type_layer(f).save(stage/"type"/f"{f.index:04}.png")
            # Quantize each print locally to preserve antialiased plate and lettering edges.
            images.append(rgb.quantize(128,method=Image.Quantize.MEDIANCUT))
            start = ticks(f.index,score.fps)
            duration = ticks(f.index+1,score.fps)-start
            durations.append(duration*10)
            p = score.rig.pose(f.aperture)
            entries.append(dict(frame=f.index,time_ms=start*10,duration_ms=duration*10,cue=f.cue+1,
                                text=score.cues[f.cue].text,phase=f.phase,aperture=round(f.aperture,6),
                                runner=round(p.runner,8),half_span=round(p.tip[0],8)))
        indexes = selected(art)
        sheet(art,[(i,images[i]) for i in indexes],stage/"contact.png","CONTACT SHEET")
        if all_frames:
            for offset in range(0,len(images),24):
                group = [(i,images[i]) for i in range(offset,min(offset+24,len(images)))]
                sheet(art,group,stage/f"frames-{offset:03}.png",f"FRAME PROOFS   {offset:03}–{group[-1][0]:03}",208)
        images[0].save(stage/"loop.gif",save_all=True,append_images=images[1:],duration=durations,
                       loop=0,disposal=1,optimize=False)
        manifest = dict(width=width,height=images[0].height,frame_count=len(images),duration_ms=sum(durations),
                        contact_frames=indexes,frames=entries)
        (stage/"frames.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        if destination.exists():
            raise ValueError(f"{destination} already exists")
        stage.rename(destination)
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("score",type=Path)
    p.add_argument("out",type=Path,help="new output directory")
    p.add_argument("--width",type=int,choices=(384,576,768,960),default=768)
    p.add_argument("--font",help="caption/title TrueType or OpenType font path")
    p.add_argument("--all-frames",action="store_true",help="also export paginated proofs of every frame")
    p.add_argument("--type-layer",action="store_true",help="also export a transparent caption-only PNG sequence")
    p.add_argument("--proof-frame",type=int,metavar="N",help="render only frame N as proof.png and transparent type.png")
    args = p.parse_args()
    if args.proof_frame is not None and (args.all_frames or args.type_layer):
        p.error("--proof-frame is a single-frame export; omit --all-frames and --type-layer")
    try:
        score = Score.parse(json.loads(args.score.read_text(encoding="utf-8")))
        data = export(score,args.out,args.width,args.all_frames,args.font,args.type_layer,args.proof_frame)
    except (OSError, ValueError) as e:
        p.exit(2,f"umbrella-type: {e}\n")
    if args.proof_frame is not None:
        print(f"{args.out}: frame {args.proof_frame} · proof.png + type.png")
        return
    print(f"{args.out}: {data['frame_count']} frames · {data['duration_ms']/1000:g} s · loop.gif + contact.png + frames.json")


if __name__ == "__main__":
    main()

"""Reopen the actual two PDF plates, translate the measured mask, verify all phases."""
import argparse
import csv
from io import BytesIO
import json
from pathlib import Path

import fitz
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from album import new_folder, recipe, sha

PT = 72/25.4

def require(test,message):
    if not test:
        raise ValueError(message)

def read_plates(folder,frames,slit,density):
    w,h=frames[0].size
    n=len(frames)
    pitch=n*slit
    left=(210-w/density)/2
    top=78
    wanted=np.array([left,top,left+w/density,top+h/density])
    with fitz.open(folder/'paper.pdf') as paper, fitz.open(folder/'film.pdf') as mask:
        for doc in (paper,mask):
            require(len(doc)==1 and np.allclose(np.array(doc[0].rect)[2:]/PT,[210,297],atol=.001),'expected one A4 page')
        p=paper[0]
        objects=p.get_images()
        require(len(objects)==1,'expected one paper image')
        xref=objects[0][0]
        positions=p.get_image_rects(xref)
        require(len(positions)==1 and np.allclose(np.array(positions[0])/PT,wanted,atol=.001),'paper artwork scale / placement differs')
        raw=Image.open(BytesIO(paper.extract_image(xref)['image'])).convert('RGB')
        require(raw.size==(w,h),'wrong embedded paper dimensions')
        # Interpret the full extended film. Coordinates are measured from PDF paths.
        xs=left+(np.arange(-pitch,w+pitch)+.5)/density
        opaque=np.zeros(len(xs),dtype=bool)
        bands=[]
        for draw in mask[0].get_drawings():
            if draw['type']!='f':
                continue
            require(draw['fill']==(0.,0.,0.) and draw['fill_opacity']==1
                    and len(draw['items'])==1 and draw['items'][0][0]=='re','unexpected film ink')
            x0,y0,x1,y1=np.array(draw['rect'])/PT
            require(np.allclose([y0,y1],[wanted[1],wanted[3]],atol=.001),'bar height differs from print')
            require(abs((x1-x0)-(n-1)*slit/density)<.001,'wrong measured bar width')
            opaque|=(xs>=x0)&(xs<x1)
            bands.append([float(x0),float(x1)])
        require(len(bands)>0,'no film bars')
        # Read the independently rasterized PDF on two scanlines; position each
        # probe at the interior of its source pixel on a 4x raster.
        scale=4*density/PT
        yref=(top+h/density/2)*PT
        probe_rect=fitz.Rect((left-pitch/density)*PT,yref-.5*PT,
                             (left+(w+pitch)/density)*PT,yref+.5*PT)
        pix=mask[0].get_pixmap(matrix=fitz.Matrix(scale,scale),clip=probe_rect,
                              colorspace=fitz.csGRAY,alpha=False)
        grey=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
        sample_x=(xs*PT*scale).astype(int)-pix.x
        require(np.array_equal(grey[pix.height//2,sample_x]<128,opaque),'rendered film disagrees with bar geometry')
        return np.asarray(raw),~opaque,bands

def registration_sweep(path, bands, width, slit, density, phases):
    """Integrate partial slit coverage in millimetres from the reopened film bars."""
    left = 105 - width / density / 2
    pixels = left + np.arange(width) / density
    frame_index = np.arange(width) // slit % phases
    with path.open("w", newline="") as output:
        rows = csv.writer(output)
        rows.writerow(["phase", "film_scale", "offset_mm", "visible_width_mm",
                       "off_phase_width_mm", "off_phase_fraction"])
        for phase in range(phases):
            for scale in (0.995, 1.0, 1.005):
                for fraction in (-0.5, -0.25, 0, 0.25, 0.5):
                    delta = fraction * slit / density
                    shift = phase * slit / density + delta
                    visible = np.full(width, 1 / density)
                    # Width of the intersection of each opaque PDF bar with each paper pixel.
                    for start, end in bands:
                        start = 105 + (start - 105) * scale + shift
                        end = 105 + (end - 105) * scale + shift
                        visible -= np.maximum(0, np.minimum(pixels + 1/density, end) -
                                              np.maximum(pixels, start))
                    visible = np.clip(visible, 0, 1/density)
                    total = visible.sum()
                    wrong = visible[frame_index != phase].sum()
                    rows.writerow([phase+1, scale, round(delta, 8), round(total, 8),
                                   round(wrong, 8), round(wrong / total, 8)])


def font(size):
    return ImageFont.load_default(size=size)

def comparison(data,visible,period):
    """Fill a pitch only from its surviving samples. Unseen tail stays black."""
    h,w,_ = data.shape
    blocks=(w+period-1)//period
    pad=blocks*period-w
    colors=np.pad(data,((0,0),(0,pad),(0,0))).reshape(h,blocks,period,3)
    weights=np.pad(visible,(0,pad)).reshape(blocks,period)
    counts=weights.sum(axis=1)
    sums=(colors*weights[None,:,:,None]).sum(axis=2)
    means=(sums/np.maximum(1,counts)[None,:,None]).round().astype(np.uint8)
    return Image.fromarray(np.repeat(means,period,axis=1)[:,:w])

def add_panel(canvas,im,x,y,max_w=480,max_h=260):
    scaled=im.copy()
    scaled.thumbnail((max_w,max_h),Image.Resampling.LANCZOS)
    canvas.paste(scaled,(x+(max_w-scaled.width)//2,y+(max_h-scaled.height)//2))

def verify(recipe_file,edition,output):
    spec,frames,slit,density=recipe(recipe_file)
    book=json.loads((edition/'edition.json').read_text())
    require(book['recipe_sha256']==sha(recipe_file),'recipe differs from edition')
    expected_inputs=[{'file':p,'sha256':sha(recipe_file.parent/p)} for p in spec['frames']]
    require(book['frames']==expected_inputs,'source frame hashes differ')
    for filename in ('paper.pdf','film.pdf'):
        require(book['pdf_sha256'][filename]==sha(edition/filename),f'{filename}: print hash differs')
    data,holes,bands=read_plates(edition,frames,slit,density)
    h,w,_=data.shape
    pitch=slit*len(frames)
    phase_rows=[]
    panels=[]
    width=1008
    with new_folder(output) as dest:
        for index in range(len(frames)+1):
            k=index%len(frames)
            shift=index*slit
            visible=holes[pitch-shift:pitch-shift+w]
            # A second oracle checks all positions, even when identical
            # background colors in neighbouring drawings could hide leakage.
            expected=(np.arange(w)%(pitch)>=k*slit)&(np.arange(w)%pitch<(k+1)*slit)
            require(np.array_equal(visible,expected),f'wrong visible columns at phase {index}')
            source=np.asarray(frames[k])
            wrong=int(np.count_nonzero(np.any(data[:,visible]!=source[:,visible],axis=2)))
            require(wrong==0,f'phase {index}: {wrong} mismatching source pixels')
            phase_rows.append({'step':index,'frame':k+1,'shift_right_mm':shift/density,
                               'visible_columns':int(visible.sum()),'visible_pixels':int(visible.sum())*h,
                               'source_pixel_mismatches':wrong})
            if index==len(frames):
                break
            masked=data.copy()
            masked[:,~visible]=0
            visual=Image.fromarray(masked)
            visual.save(dest/f'phase-{index+1:02}.png',optimize=True)
            decoded=comparison(data,visible,pitch)
            card=Image.new('RGB',(width,375),'#fbf6e9')
            d=ImageDraw.Draw(card)
            title_size = 28
            while d.textlength(spec['title'], font=font(title_size)) > width - 290:
                title_size -= 1
            d.text((18,13),spec['title'],font=font(title_size),fill='#163644')
            d.text((width-255,23),f'POSE {index+1:02} / {len(frames):02}     +{shift/density:g} mm',font=font(15),fill='#163644')
            d.line((18,55,width-18,55),fill='#859589')
            add_panel(card,visual,16,65)
            add_panel(card,decoded,512,65)
            d.text((18,335),'01   Paper through the translated film',font=font(16),fill='#163644')
            d.text((513,335),'02   Visible colors averaged over each pitch',font=font(16),fill='#163644')
            panels.append(card)
        panels[0].save(dest/'cycle.gif',save_all=True,append_images=panels[1:],
                       duration=270,loop=0,optimize=False,disposal=2)
        selected=sorted(set([0,len(frames)//2,len(frames)-1]))
        strip=Image.new('RGB',(width,375*len(selected)))
        for i,idx in enumerate(selected):
            strip.paste(panels[idx],(0,i*375))
        strip.save(dest/'contact.png',optimize=True)
        registration_sweep(dest/'registration.csv', bands, w, slit, density, len(frames))
        report={'edition':spec['title'],'window_pixels':[w,h],'measured_pdf_mask_bars':len(bands),
                'measured_first_bar_mm':bands[0],'rendered_mask_probe_columns':len(holes),
                'phase_results':phase_rows,'paper_sha256':sha(edition/'paper.pdf'),
                'film_sha256':sha(edition/'film.pdf')}
        (dest/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'{output}: {len(frames)} phases and wrap verified against reopened PDFs')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('recipe',type=Path)
    ap.add_argument('edition',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    try:
        verify(args.recipe,args.edition,args.output)
    except (OSError,ValueError,KeyError,fitz.FileDataError) as e:
        ap.exit(2,f'slit-proof: {e}\n')

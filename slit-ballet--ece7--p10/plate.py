"""Typeset a contact print from the actual three released editions and their maps."""
import argparse
import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("works",type=Path)
parser.add_argument("output",type=Path)
args = parser.parse_args()
paper = (239,232,212)
ink = (37,35,42)
red = (162,57,40)
sheet = Image.new("RGB",(1344,1380),paper)
d = ImageDraw.Draw(sheet)
fonts = Path("/usr/share/fonts/truetype/dejavu")
def label(x,y,text,size,face="SansMono",colour=ink):
    font_file = fonts / f"DejaVu{face}.ttf"
    font = ImageFont.truetype(str(font_file),size) if font_file.exists() else ImageFont.load_default(size=size)
    d.text((x,y),text,font=font,fill=colour,anchor="lt")

label(44,36,"KINETIC STUDY     /     SLIT BALLET",19)
label(1083,36,"OPTICAL PLATES",19)
d.line((44,71,1300,71),fill=ink,width=2)
label(42,98,"The Pleated Hour",73,"Serif")
label(44,197,"One loop, two wings, three ways to cut time.",23,"Sans")
d.line((44,248,1300,248),fill=ink,width=2)

plates = [("threshold","Threshold","A stationary slit",0.35),("needle","Needle","A tilting slit",0.58),
          ("return","Return","A pause and reversal",0.42)]
with Image.open(args.works/"the-pleated-hour.gif") as film:
    for i,(folder,title,caption,phase) in enumerate(plates):
        y = 271+i*355
        with Image.open(args.works/folder/"print.png") as print_image:
            sheet.paste(print_image.resize((862,316),Image.Resampling.LANCZOS),(438,y))
        label(44,y+2,"EXPOSURE  "+str(i+1).zfill(2),17,colour=red)
        label(42,y+37,title,46,"Serif")
        label(44,y+98,caption,20,"Sans")
        with (args.works/folder/"map.csv").open() as fp:
            samples=list(csv.DictReader(fp))
        row=samples[round(phase*(len(samples)-1))]
        film.seek(int(row["frame_index"]))
        pose=film.convert("RGB")
        ImageDraw.Draw(pose).line((int(row["source_x_top"]),0,int(row["source_x_bottom"]),pose.height-1),
                                  width=3,fill=(255,248,206))
        sheet.paste(pose.resize((184,127),Image.Resampling.LANCZOS),(44,y+140))
        label(44,y+280,f'SOURCE {film.tell():03}  /  COLUMN {int(row["output_x"]):03}',15)
        if i < len(plates)-1:
            d.line((44,y+334,1300,y+334),fill=(140,132,117))
d.line((44,1324,1300,1324),fill=ink,width=2)
label(44,1340,"SOURCE  512 x 352  /  120 FRAMES",16)
label(936,1340,"THREE PRINTS   960 x 352 EACH",16)
with args.output.open("xb") as handle:
    sheet.save(handle,format="JPEG",quality=92,subsampling=0)

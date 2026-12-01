"""Build an isolated FITS fixture in which equal-size images have different sensor origins."""
import argparse
from pathlib import Path
from make_sample import image


def make(out):
    out.mkdir(parents=True, exist_ok=False)
    regular = [("INSTRUME","CCD-A"),("XBINNING",1),("YBINNING",1),("GAIN",100),
               ("OFFSET",20),("CCD-TEMP",-10),("EXPTIME",60),("FILTER","R"),("OPTTRAIN","A")]
    for i,(filename,kind,x,mode) in enumerate((
            ("lights/science","LIGHT",40,"slow"), ("masters/dark-ok","MASTER DARK",40,"slow"),
            ("masters/same-size-shifted","MASTER DARK",0,"slow"),("masters/fast","MASTER DARK",40,"fast"),
            ("masters/no-origin","MASTER DARK",None,"slow"),("masters/flat","MASTER FLAT",40,"slow"),
            ("masters/bias","MASTER BIAS",40,"slow"))):
        cards=[("IMAGETYP",kind),*regular,("READMODE",mode),("YORGSUBF",20)]
        if x is not None:cards.append(("XORGSUBF",x))
        image(out/(filename+".fits"),cards,i,"light" if kind=="LIGHT" else kind.split()[-1].lower())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    make(parser.parse_args().out)

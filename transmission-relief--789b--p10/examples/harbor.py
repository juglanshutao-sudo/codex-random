"""Original grayscale illustration, Lighthouse on the western breakwater."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

w,h = 600,400
y,x = np.mgrid[:h,:w]
sky = 150+65*y/h+20*np.exp(-((x-440)**2+(y-110)**2)/17000)
im = Image.fromarray(sky.astype('uint8'))
d=ImageDraw.Draw(im)
d.ellipse((390,42,502,154), fill=246)
d.polygon([(0,248),(86,225),(134,231),(226,205),(259,216),(310,202),(385,230),(449,218),(490,226),(540,204),(599,211),(599,279),(0,279)], fill=124)
d.rectangle((0,256,w,h),fill=176)
for i in range(28):
    yy=262+(i*43)%135
    xx=(i*83)%w
    d.line((xx,yy,xx+8+(i*17)%78,yy),fill=207,width=2+i%2)
d.polygon([(0,243),(57,237),(79,229),(104,234),(143,250),(187,264),(207,271),(0,293)],fill=54)
d.polygon([(65,235),(77,141),(99,141),(111,242)],fill=218)
d.polygon([(69,208),(73,188),(102,188),(106,208)],fill=79)
d.rectangle((75,125,101,141),fill=54)
d.rectangle((80,127,96,138),fill=249)
d.polygon([(70,125),(88,108),(106,125)],fill=66)
d.line((88,109,88,99),fill=62,width=3)
d.polygon([(358,284),(393,282),(437,279),(421,293),(374,295)],fill=48)
d.line((398,284,398,190),fill=68,width=3)
d.polygon([(394,200),(389,274),(352,274)],fill=238)
d.polygon([(402,216),(433,272),(404,272)],fill=113)
d.polygon([(0,368),(65,359),(101,367),(156,353),(214,363),(260,358),(306,379),(385,381),(437,396),(470,399),(0,399)],fill=83)
im.save(Path(__file__).with_name("harbor.png"))

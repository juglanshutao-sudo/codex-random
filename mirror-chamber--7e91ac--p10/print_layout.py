"""Measured typesetting for the art plates and numbered reflection proofs."""
from PIL import Image, ImageDraw, ImageFont

PAPER = "#f2e8d0"
INK = "#20363e"
ORDERS = [(244,222,181),(246,172,82),(223,102,64),(170,69,71),(93,61,81),(49,61,84),(42,84,93),(48,111,108),(98,141,113)]

def font(size):
    return ImageFont.load_default(size=size)

def order_color(k):
    if k<len(ORDERS):
        return ORDERS[k]
    return tuple(100+(k*m)%132 for m in (43,61,87))

def lines(text, face, width):
    """Retain word boundaries when possible and split a single wide word."""
    remaining=" ".join(text.split())
    while remaining:
        end=len(remaining)
        while end>1 and face.getlength(remaining[:end])>width:
            end-=1
        if end<len(remaining):
            space=remaining.rfind(" ",0,end+1)
            if space>0:
                end=space
        yield remaining[:end].strip()
        remaining=remaining[end:].lstrip()

def plate_layout(w,h,title,index,total,max_order):
    pad=max(10,round(w*.037)); gap=max(5,round(w*.012))
    small=font(max(10,round(w*.017))); large=font(max(18,round(w*.061)))
    blocks=[]
    def row(labels,y,face):
        left,right=labels
        if right and face.getlength(left)+face.getlength(right)+gap>w:
            return row((right,None),row((left,None),y,face)+3,face)
        for text,is_right in [(left,False),(right,True)]:
            if not text:
                continue
            pieces=list(lines(text,face,w))
            for line in pieces:
                x=pad+w-face.getlength(line) if is_right else pad
                blocks.append((round(x),y,line,face))
                if len(pieces)>1:
                    y+=face.size+2
        return y+face.size+2
    y=row(("THE ESTUARY   /   MIRROR THEATRE",f"PLATE {index:02d} / {total:02d}"),gap+2,small)+gap
    for line in lines(title,large,w):
        blocks.append((pad,y,line,large))
        y+=large.size+gap
    top=y+gap//2
    rule=top+h+gap
    end=row(("SALT MARSH   /   THREE REFLECTING WALLS",f"ORDERS  0 - {max_order}"),rule+gap//2+3,small)
    return (w+2*pad,end+gap), (pad,top),rule,blocks

def framed(art,act,index,total,order):
    field=Image.fromarray(art); w,h=field.size
    size,(pad,top),rule,blocks=plate_layout(w,h,act["title"],index,total,int(order.max()))
    sheet=Image.new("RGB",size,PAPER);draw=ImageDraw.Draw(sheet)
    for x,y,line,face in blocks:
        draw.text((x,y),line,fill=INK,font=face,anchor="lt")
    sheet.paste(field,(pad,top))
    draw.line((pad,rule,pad+w,rule),fill=INK)
    return sheet

def order_proof(field,orders,index):
    w,h=field.size; margin=max(10,round(w*.027))
    face=font(max(10,round(w*.019))); gap=max(5,round(w*.01))
    cell=max(38,round(w*.072)); cols=max(1,w//cell)
    header=list(lines(f"PLATE {index:02d}   /   MIRROR REFLECTIONS",face,w))
    row_h=face.size+gap*2
    top=margin+len(header)*(face.size+2)+gap
    num_rows=(len(orders)+cols-1)//cols
    sheet=Image.new("RGB",(w+2*margin,top+h+gap+num_rows*row_h+margin),PAPER)
    d=ImageDraw.Draw(sheet)
    for j,line in enumerate(header):
        d.text((margin,margin+j*(face.size+2)),line,font=face,fill=INK,anchor="lt")
    sheet.paste(field,(margin,top))
    for j,order in enumerate(orders):
        x=margin+(j%cols)*cell; y=top+h+gap+(j//cols)*row_h
        d.rectangle((x,y,x+face.size,y+face.size),fill=order_color(order),outline=INK)
        d.text((x+face.size+4,y),str(order),font=face,fill=INK,anchor="lt")
    return sheet

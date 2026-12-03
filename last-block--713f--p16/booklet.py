"""A4 landscape reading copy. Scaled cutting templates are separate SVGs."""
from PIL import Image,ImageDraw

def make_book(folder,report,font):
    pages=[];w,h=1684,1191
    def page():
        canvas=Image.new('RGB',(w,h),(246,241,228))
        pages.append(canvas)
        return canvas,ImageDraw.Draw(canvas)
    def paste(canvas,im,box):
        im=im.copy();im.thumbnail(box[2:],Image.Resampling.LANCZOS);canvas.paste(im,box[:2])
    canvas,d=page()
    d.text((76,54),'过汊',font=font(75,True),fill='#29362f')
    d.text((77,170),'最后一块版   /   一只鹭从伏岸、蹬水到越过汊口',font=font(29),fill='#4a5247')
    paste(canvas,Image.open(folder/'edition.jpg'),(76,270,w-152,840))
    d.text((76,1100),'单块横版减刻四次。翻页看纸面变化，随页小图朝向木版。',font=font(24),fill='#4a5247')
    inks=['稻黄','陶红','汊青','夜墨']
    statements=['纸白先从木版上刻去。','本刀把稻黄留在纸上。','新刻的部分停在陶红。','最后印下芦叶、鸟喙和翼尖的深色。']
    for stage,rec in enumerate(report['states'],1):
        canvas,d=page()
        d.text((76,42),f'第{stage}次印    {inks[stage-1]}',font=font(48,True),fill='#29362f')
        d.text((1608,70),f'{stage}  /  4',font=font(25),fill='#4a5247',anchor='ra')
        paste(canvas,Image.open(folder/f'proof-{stage:02}.jpg'),(76,138,1532,682))
        paste(canvas,Image.open(folder/f'block-{stage:02}.jpg'),(76,866,556,249))
        x=684
        d.text((x,860),'镜像版面    /    本刀刻除的位置以砖红表示',font=font(28),fill='#29362f')
        d.text((x,922),statements[stage-1],font=font(33,True),fill='#29362f')
        d.text((x,990),f"凸面存留 {rec['remaining']:,} 格    本印偏移 {tuple(rec['offset'])} 格",font=font(23),fill='#4a5247')
        for i,rgb in enumerate([report['paper']]+[s['nominal_prefix_rgb'] for s in report['states'][:stage]]):
            d.rectangle((x+i*72,1056,x+60+i*72,1092),fill=tuple(rgb),outline='#8b8677')
        d.text((x,1101),'色票由裸纸排至本印的名义墨色',font=font(21),fill='#4a5247')
    canvas,d=page()
    d.text((76,54),'当纸移动了',font=font(60,True),fill='#29362f')
    d.text((76,160),'同一处鸟首的压力与套准试验',font=font(30),fill='#4a5247')
    paste(canvas,Image.open(folder/'pressure.jpg'),(76,255,770,650))
    paste(canvas,Image.open(folder/'witness.png'),(870,255,740,460))
    d.text((875,615),'喙根的一格先后接到稻黄、陶红和夜墨。',font=font(26),fill='#29362f')
    d.text((875,667),'汊青的凸面在这一次印压时落在旁边。',font=font(26),fill='#29362f')
    d.text((76,975),'制版用单独的镜像 SVG，版宽 260 mm。此图册适合横向 A4 阅读。',font=font(28),fill='#4a5247')
    pages[0].save(folder/'folio.pdf',save_all=True,append_images=pages[1:],resolution=144,quality=87,
                  title='Crossing the Channel - reduction print folio')

"""Five-leaf stock proof. Print orientation in each net is R | E | V."""
from pathlib import Path
from PIL import Image, ImageDraw

if __name__ == '__main__':
    stock = Image.new('RGB',(575,142),'#f5edde')
    p=ImageDraw.Draw(stock)
    for i in range(5):
        y=13+i*24
        for x, color in ((14,'#b85532'),(175,'#c49b55'),(330,'#29556a')):
            p.rectangle((x,y,x+126,y+15), fill=color)
            p.line((x+12+i*18,y+15,x+29+i*18,y),fill='#fff2cf',width=4)
        p.text((490,y),f'LEAF {i+1:02}', fill='#34413e')
    stock.save(Path(__file__).with_name('v0-stock.png'))

"""Audit exported paper pages independently of the layout generator."""
import fitz
from wick import BASE

for pdf, signatures in {
    'shop-ledgers.pdf':['渡口蜡铺','后台蜡铺','抄经蜡铺'],
    'rulebook.pdf':['灯芯账','今晚先别交','刚好够续租'],
    'closed-ledgers.pdf':['渡口蜡铺','后台蜡铺','抄经蜡铺']
}.items():
    with fitz.open(BASE/'print'/pdf) as book:
        assert len(book)==len(signatures)
        for i,(page,expected) in enumerate(zip(book,signatures),1):
            assert abs(page.rect.width-595.28)<.01 and abs(page.rect.height-841.89)<.01
            assert expected in page.get_text() and '\ufffd' not in page.get_text()
            blocks=page.get_text('blocks')
            assert all(x>=20 and y>=15 and r<=576 and b<=827 for x,y,r,b,*unused in blocks)
            fonts=[f for f in page.get_fonts() if f[4] in ('body','serif')]
            assert len(fonts)==2 and all(len(book.extract_font(f[0])[3])>1024 for f in fonts)
            print(pdf,i,expected,'A4, text inside print margins, both Chinese fonts embedded')

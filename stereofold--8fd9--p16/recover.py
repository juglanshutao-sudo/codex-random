"""Centered, windowed disparity recovery from a standalone lossless plate."""
from array import array
from math import comb, floor
from PIL import Image, ImageChops, ImageFilter

from formats import LIMIT
from plate_quality import visible_plate

GRID_STEP = 3
MIN_MARGIN = 31       # 12 percentage points above the next shift


def window_policy(rgb, candidates):
    # Estimate same-color probability from up to 65,536 deterministic samples.
    sample = rgb.copy()
    sample.thumbnail((256,256), Image.Resampling.NEAREST)
    n = sample.width * sample.height
    chance = sum((count/n)**2 for count, _ in sample.getcolors(65536))
    radius = 2 if chance <= 0.25 else 3
    area = (2*radius+1)**2
    # A binomial independent-dot null is a tuning baseline. Woven pixels and
    # correlated artwork need not be independent; local estimates remain tentative.
    tail = 0.0
    required = area+1
    for k in range(area,-1,-1):
        tail += comb(area,k) * chance**k * (1-chance)**(area-k)
        if tail*candidates > 0.0005:
            break
        required = k
    threshold = max(0.52, required/area)
    return radius, floor(threshold*255+0.5), chance


def recover(art, near, far, policy=window_policy):
    w,h = art.size
    if w*h > LIMIT or not 1 <= near < far <= min(65535,w//2):
        raise ValueError('搜索范围须包含至少两个整数位移，最远不能超过半个画宽或 65535 像素')
    if w*h*(far-near+1) > 500_000_000:
        raise ValueError('待比较的像素对超过 5 亿；请缩小位移区间或裁取局部图样')
    rgb, issue = visible_plate(art)
    if issue:
        raise ValueError('校样需要完全不透明且可辨色的点图：'+issue)
    radius, min_best, chance = policy(rgb, far-near+1)
    if h < radius*2+1 or w-far < radius*2+1:
        raise ValueError('图像太小，无法容纳完整的搜索窗口')
    grid = ((w+GRID_STEP-1)//GRID_STEP, (h+GRID_STEP-1)//GRID_STEP)
    n = grid[0]*grid[1]
    best, runner = bytearray(n), bytearray(n)
    shifts = array('H',[0])*n
    parity = Image.frombytes('L',(1,h),bytes(255*(y&1) for y in range(h))).resize((w,h),Image.Resampling.NEAREST)

    for s in range(near,far+1):
        a = rgb.crop((0,0,w-s,h))
        b = rgb.crop((s,0,w,h))
        r,g,blue = ImageChops.difference(a,b).split()
        equals = ImageChops.lighter(ImageChops.lighter(r,g),blue).point([255]+[0]*255)
        centered = Image.new('L',(w,h))
        centered.paste(equals,(s//2,0))
        if s%2:
            # Shift odd rows to the same center convention used when weaving.
            odd = Image.new('L',(w,h))
            odd.paste(equals,(s//2+1,0))
            centered.paste(odd,mask=parity)
        scores = centered.filter(ImageFilter.BoxBlur(radius)).resize(grid,Image.Resampling.NEAREST)
        for i,v in enumerate(scores.tobytes()):
            if v > best[i]:
                runner[i],best[i],shifts[i] = best[i],v,s
            elif v > runner[i]:
                runner[i] = v

    gray, alpha, confidence = bytearray(n), bytearray(n), bytearray(n)
    eligible = supported = 0
    for i, s in enumerate(shifts):
        gx,gy = i%grid[0], i//grid[0]
        x,y = int((gx+0.5)*w/grid[0]), int((gy+0.5)*h/grid[1])
        edge = (far+1)//2+radius
        if x < edge or x >= w-edge or y < radius or y >= h-radius:
            shifts[i] = 0
            continue
        eligible += 1
        gap = best[i]-runner[i]
        confidence[i] = gap
        if best[i] < min_best or gap < MIN_MARGIN:
            shifts[i] = 0
            continue
        supported += 1
        gray[i], alpha[i] = round(255*(far-s)/(far-near)),255

    def expand(image):
        return image.resize((w,h),Image.Resampling.NEAREST)

    shift_image = Image.new('I;16',grid)
    shift_image.putdata(shifts)
    visual = Image.merge('LA',(Image.frombytes('L',grid,bytes(gray)),Image.frombytes('L',grid,bytes(alpha))))
    metrics = dict(search_px=[near,far], window_px=2*radius+1, grid=list(grid),
                   total_cells=n, eligible_cells=eligible, estimated_cells=supported,
                   unknown_interior_cells=eligible-supported, border_cells=n-eligible,
                   estimated_fraction=round(supported/eligible,6) if eligible else None,
                   estimated_chance_agreement=round(chance,6), minimum_agreement=min_best/255, minimum_margin=MIN_MARGIN/255)
    return expand(shift_image), expand(Image.frombytes('L',grid,bytes(confidence))), expand(visual), metrics

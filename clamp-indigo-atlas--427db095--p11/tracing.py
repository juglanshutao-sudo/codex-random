"""Coordinate correspondence between open cloth pixels and the stacked packet."""
from textile import field, layer


def trace(cfg,board,dose,x,y):
    n=cfg.px
    if not (0<=x<n*cfg.cols and 0<=y<n*cfg.rows):
        raise ValueError("pixel outside cloth")
    c,u=divmod(x,n)
    r,v=divmod(y,n)
    if c%2: u=n-1-u
    if r%2: v=n-1-v
    z=layer(cfg,r,c)
    return dict(pixel=[x,y],panel_row_col=[r+1,c+1],layer=z+1,
                folded_px=[u,v],folded_mm=[round(u*cfg.pitch/(n-1),4), round(v*cfg.pitch/(n-1),4)],
                board=board,dose=dose,uptake=float(field(cfg,board,dose,z)[v,u]))


def open_pixel(cfg,z,u,v):
    """Return (x,y) for a one-based layer and zero-based folded coordinates."""
    n=cfg.px
    if not (1<=z<=cfg.rows*cfg.cols and 0<=u<n and 0<=v<n):
        raise ValueError("layer or folded pixel outside packet")
    r,slot=divmod(z-1,cfg.cols)
    c=cfg.cols-1-slot if r%2 else slot
    return c*n+(n-1-u if c%2 else u), r*n+(n-1-v if r%2 else v)


def make_case(cfg,doses):
    r,c=cfg.rows//2,cfg.cols//2
    z=layer(cfg,r,c)+1
    case=dict(board='drift',panel_row_col=[r+1,c+1],layer=z,mirror_x=bool(c%2),
              mirror_y=bool(r%2),doses=doses,points=[])
    for symbol,fu,fv in [('A',0.24,0.36),('B',0.82,0.66)]:
        uv=[round(frac*(cfg.px-1)) for frac in (fu,fv)]
        x,y=open_pixel(cfg,z,*uv)
        rows=[trace(cfg,'drift',d,x,y) for d in doses]
        case['points'].append(dict(mark=symbol,pixel=[x,y],folded_px=uv,
            folded_mm=rows[-1]['folded_mm'],uptake=[row['uptake'] for row in rows],
            open_last=trace(cfg,'open',doses[-1],x,y)['uptake']))
    return case

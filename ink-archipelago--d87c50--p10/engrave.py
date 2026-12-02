"""Cut a sampled topography into a self-contained SVG broadside."""
from collections import defaultdict
import hashlib
from html import escape
from math import cos, sin, sqrt
import json
import numpy as np
import contourpy
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
from terrain import WIDTH, HEIGHT, STEP

PLATES = {
    'narrows': ('The Narrows','I', 'Oxide & spruce'),
    'caldera': ('The Broken Caldera','II','Indigo & ochre'),
    'skerries': ('The Outer Skerries','III','Basalt & copper'),
}
# paper, water, current, beach, land, open slope, rock, etched rock, accent
INKS = {
    'narrows': ('#f5efdc','#e7e6d1','#87998b','#dbc296','#c1c096','#9ca88a','#668478','#1f4745','#a75132'),
    'caldera': ('#f5ecd9','#e0e4da','#91a1a0','#dfc184','#babfa6','#9cacab','#798e9a','#283e57','#ab7533'),
    'skerries': ('#f4eada','#e7e0cb','#9e9989','#dcb597','#b7af95','#a49f89','#747c73','#393d3d','#ab563e'),
}


def coordinates(points, close=False):
    if len(points) < 2:
        return ''
    return 'M'+' '.join(f'{x:.1f},{y:.1f}' for x,y in points)+('Z' if close else '')


def fill_above(generator, level):
    polygons, offsets = generator.filled(level, 10)
    paths = []
    for poly, rings in zip(polygons, offsets):
        for a,b in zip(rings, rings[1:]):
            paths.append(coordinates(poly[a:b:2] if b-a>20 else poly[a:b], True))
    return ''.join(paths)


def svg_path(data, attrs):
    return f'<path {attrs} d="{data}"/>'


def contours(values):
    return contourpy.contour_generator(x=np.arange(values.shape[1])*STEP,
                                      y=np.arange(values.shape[0])*STEP, z=values,
                                      fill_type='OuterOffset',line_type='Separate')


def paths_at(gen, level, min_points, stride=2):
    return ''.join(coordinates(line[::stride]) for line in gen.lines(level) if len(line)>=min_points)


def currents(distance, rng, ink, revision):
    # Tidal traces are split at the shoal. They run through the same fictional sea.
    paths = []
    phase = rng.uniform(0, 2*np.pi, 4)
    for row in range(4, HEIGHT, 6):
        x = np.arange(-5,WIDTH+5,3.)
        y = row + 8*np.sin(x/95+row/111+phase[0])+3*np.sin(x/49-row/73+phase[1])
        sample = map_coordinates(distance, [y/STEP,x/STEP], order=1,mode='nearest')
        current = np.sin(x/115 + row/83+phase[2]) + .8*np.sin(x/56-row/72+phase[3])
        keep = (current > .27) & (sample > 23) & (y>1) & (y<HEIGHT-1)
        for segment in np.split(np.flatnonzero(keep),np.flatnonzero(np.diff(np.flatnonzero(keep))!=1)+1):
            if len(segment)>7:
                if revision < 3:
                    paths.append(coordinates(np.column_stack((x[segment],y[segment]))[::2]))
                    continue
                # Let the cut lift out of the water continuously at the edges
                # of a swell and before it reaches the first shelf contour.
                above = np.clip((current[segment]-.27)/.93,0,1)
                offshore = np.clip((sample[segment]-23)/18,0,1)
                tip = np.minimum(np.arange(len(segment)),np.arange(len(segment))[::-1])
                half_width = .31*np.sqrt(above)*offshore*np.minimum(tip/8,1)
                xx = x[segment]
                yy = y[segment]
                polygon = np.column_stack((np.r_[xx,xx[::-1]],
                                           np.r_[yy-half_width,(yy+half_width)[::-1]]))
                paths.append(coordinates(polygon,True))
    if revision >= 3:
        return svg_path(''.join(paths),f'fill="{ink}" opacity=".54"')
    return svg_path(''.join(paths),f'fill="none" stroke="{ink}" stroke-width=".47" opacity=".57"')


def neighbors(tree, sites, index, radius):
    """Bisect only neighbors close enough to intersect this mark's hull."""
    center = sites[index]
    # 0.68 units = 0.17 mm; reserve room for coordinate rounding.
    clearance = .68
    near = tree.query_ball_point(center,2*radius+clearance)
    near.remove(index)
    offsets = sites[near]-center
    distance = np.linalg.norm(offsets,axis=1)
    return offsets/np.maximum(distance[:,None],1e-12), (distance-clearance)/2


def clip_lens(controls, center, normals, limits):
    """Trim a close cut's edges without thinning its center or moving its site."""
    crossing=(controls-center)@normals.T > limits
    active=np.flatnonzero(crossing.any(axis=0))
    if not len(active):
        return None
    a,c,b,e=controls
    t=np.arange(9)[:,None]/9
    # Quadratic control hull encloses the curve. Flatten only an affected lens.
    poly=np.vstack(((1-t)**2*a+2*(1-t)*t*c+t*t*b,
                    (1-t)**2*b+2*(1-t)*t*e+t*t*a))
    for i in active:
        signed = (poly-center)@normals[i]-limits[i]
        if np.all(signed<=0):
            continue
        if np.all(signed>0):
            return ''
        kept=[]
        for j,point in enumerate(poly):
            previous=j-1
            if (signed[j]<=0)!=(signed[previous]<=0):
                fraction=signed[previous]/(signed[previous]-signed[j])
                kept.append(poly[previous]+fraction*(point-poly[previous]))
            if signed[j]<=0:
                kept.append(point)
        poly=np.asarray(kept)
    if len(poly)<3:
        return ''
    # Round a newly cut face back into the lens. Each corner is cut inside
    # its polygon, so this smoothing cannot encroach on the neighboring site.
    following=np.roll(poly,-1,axis=0)
    soft=np.empty((2*len(poly),2))
    soft[::2]=.72*poly+.28*following
    soft[1::2]=.28*poly+.72*following
    return coordinates(soft,True)


def etch(sites, z, shadow, tide, rng, palette, revision):
    _,_,_,beach,_,light,rock,dark,accent=palette
    gy,gx=np.gradient(gaussian_filter(z,2),STEP)
    def at(a):
        return map_coordinates(a,[sites[:,1]/STEP,sites[:,0]/STEP],order=1,mode='nearest')
    levels, sides = at(z), at(shadow)
    # Strokes approach an isohypse at an oblique angle. Paired cuts swing
    # around peaks and open into isolated stipples at shoals.
    dirs=np.arctan2(at(gy),at(gx)) + 1.15
    sizes=np.clip(1.02 + 1.35*(levels-tide) + 1.15*sides,.7,3.6)
    sizes *= np.sqrt(4300/len(sites))
    paths=defaultdict(list)
    tree = cKDTree(sites) if revision >= 3 else None
    for index, ((x,y),z0,side,angle,size) in enumerate(zip(sites,levels,sides,dirs,sizes)):
        angle += rng.normal(0,.10)
        u,v=cos(angle),sin(angle)
        def stroke(px,py,length,width,bend):
            # A tapered closed lens lets both pointed ends survive SVG scaling.
            ax,ay=px-u*length,py-v*length
            bx,by=px+u*length,py+v*length
            if tree is not None:
                controls=np.array(((ax,ay),(px-v*(width+bend),py+u*(width+bend)),
                                   (bx,by),(px-v*(bend-width),py+u*(bend-width))))
                clipped=clip_lens(controls,sites[index],normals,limits)
                if clipped is not None:
                    return clipped
            return (f'M{ax:.1f},{ay:.1f}Q{px-v*(width+bend):.1f},{py+u*(width+bend):.1f} '
                    f'{bx:.1f},{by:.1f}Q{px-v*(bend-width):.1f},{py+u*(bend-width):.1f} '
                    f'{ax:.1f},{ay:.1f}Z')
        if z0<tide+.034:
            ink = accent if rng.random()<.65 else rock
            length = size*rng.uniform(.55,.98)
            width=.68*sqrt(size)
        else:
            ink = dark if rng.random()<.38+.59*side else rock
            length = size*rng.uniform(.91,1.59)
            width = size*(.40+.19*side)
        paired = z0>tide+.10 and side>.33
        if tree is not None:
            # Upper bound for both primary and offset secondary control hulls.
            radius=max(length,.27*size+width)
            if paired:
                radius=max(radius,np.hypot(.78*length,1.05*size),1.27*size+.55*width)
            normals,limits=neighbors(tree,sites,index,radius)
        paths[ink].append(stroke(x,y,length,width, .27*size))
        if paired:
            # Cutting a second sliver creates directional grain without a grid.
            offset = size*1.05
            paths[ink].append(stroke(x-v*offset,y+u*offset,length*.78,width*.55,.22*size))
    return ''.join(svg_path(''.join(d),f'fill="{ink}"') for ink,d in paths.items())


def render_svg(seed, plate, sites, z, shadow, tide, recipe):
    title,number,inknames=PLATES[plate]
    palette=INKS[plate]
    paper,water,current,beach,land,open_slope,rock,dark,accent=palette
    rng=np.random.default_rng(seed+995831)
    gen=contours(z)
    dist=distance_transform_edt(z<tide)*STEP
    coast=contours(gaussian_filter(dist,2))
    title_text = escape(title)
    root=[f'<svg xmlns="http://www.w3.org/2000/svg" width="240mm" height="215mm" viewBox="0 0 960 860" role="img" aria-labelledby="title desc">',
          f'<title id="title">{title_text} — Ink Archipelago</title>',
          f'<desc id="desc">An original etched island plate in {escape(inknames.lower())}, seeded edition {seed}. Local pairs of cuts turn around the high ground.</desc>',
          f'<metadata>{escape(json.dumps(recipe,sort_keys=True))}</metadata>',
          '<defs><clipPath id="plate"><rect width="840" height="650"/></clipPath></defs>',
          f'<rect width="960" height="860" fill="{paper}"/>',
          f'<g transform="translate(60 49)" clip-path="url(#plate)"><rect width="840" height="650" fill="{water}"/>',
          currents(dist,rng,current,recipe["format_version"])]
    for level,w in [(2,.85),(5,.81),(9,.67),(14,.59),(20,.53)]:
        root.append(svg_path(paths_at(coast,level,12),f'fill="none" stroke="{current}" stroke-width="{w}"'))
    for level,ink in [(tide-.052,beach),(tide+.004,land),(tide+.14,open_slope),(tide+.39,rock)]:
        root.append(svg_path(fill_above(gen,level),f'fill="{ink}" fill-rule="evenodd"'))
    root.append(svg_path(paths_at(gen,tide-.052,10),f'fill="none" stroke="{dark}" stroke-width=".70" opacity=".77"'))
    root.append(etch(sites,z,shadow,tide,rng,palette,recipe["format_version"]))
    root.extend(['</g>',
                 f'<rect x="60" y="49" width="840" height="650" fill="none" stroke="{dark}" stroke-width=".65"/>',
                 f'<g fill="{dark}" font-family="monospace" font-size="11" letter-spacing="1.8">',
                 '<text x="60" y="34">INK ARCHIPELAGO</text>',
                 f'<text x="900" y="34" text-anchor="end">PLATE {number}</text></g>',
                 f'<text x="60" y="765" font-size="48" font-family="serif" font-style="italic" fill="{dark}">{title_text}</text>',
                 f'<text x="62" y="803" font-size="14" font-family="serif" fill="{dark}">{escape(inknames)}  ·  Digital intaglio study</text>',
                 ])
    if recipe['format_version'] == 1:
        root.extend([f'<g fill="{dark}" font-family="monospace" text-anchor="end" font-size="12">',
                     f'<text x="900" y="769">Seed {seed}</text><text x="900" y="792">{len(sites):,} sites</text></g>'])
    else:
        code = hashlib.sha256(json.dumps(recipe,sort_keys=True).encode('utf-8')).hexdigest()[:12].upper()
        root.extend([f'<g fill="{dark}" font-family="monospace" text-anchor="end" font-size="12">',
                     f'<text x="900" y="751">Seed {seed} · {len(sites):,} sites</text>',
                     f'<text x="900" y="774">Tide {tide} · {recipe["passes"]} passes</text>',
                     f'<text x="900" y="797">v{recipe["format_version"]} / {code[:6]}-{code[6:]}</text></g>'])
    root.extend([f'<path d="M60 821H900" stroke="{dark}" stroke-width=".65"/>', '</svg>'])
    return '\n'.join(root)+'\n'

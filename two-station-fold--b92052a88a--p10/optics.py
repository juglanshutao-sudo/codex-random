"""Finite pinhole cameras and a vertical accordion with an opaque unprinted back."""
from dataclasses import dataclass
import math
import numpy as np

PAPER = np.array([248, 244, 231], dtype=np.uint8)
BACK = np.array([223, 216, 195], dtype=np.uint8)
PIXELS_PER_MM = 10

def edges(config, delta=0):
    theta = math.radians(config['angle_deg'] + delta)
    i = np.arange(config['faces'] + 1)
    return np.column_stack(((i-config['faces']/2)*config['face_mm']*math.cos(theta),
                            i%2*config['face_mm']*math.sin(theta)))

@dataclass
class Frame:
    u0: float
    u1: float
    vmax: float

    @property
    def aspect(self):
        return (self.u1-self.u0)/(2*self.vmax)

class Camera:
    def __init__(self, station):
        self.eye = np.array(station, dtype=float)
        norm = np.linalg.norm(self.eye)
        self.forward = -self.eye/norm
        self.right = np.array([self.eye[1], -self.eye[0]])/norm

    def project(self, points):
        relative = points-self.eye
        depth = relative @ self.forward
        if np.any(depth <= 1):
            raise ValueError('A fold crosses the eye plane. Increase station distance.')
        return (relative @ self.right)/depth, depth

    def frame(self, vertices, height):
        u, depth = self.project(vertices)
        return Frame(u.min(), u.max(), height/(2*depth.max()))

    def hit(self, rays, vertices):
        """Find the nearest fold in perspective using linear inverse-depth interpolation."""
        us, ts = self.project(vertices)
        depth = np.full(rays.shape, np.inf)
        face = np.full(rays.shape, -1, dtype=int)
        fraction = np.zeros(rays.shape)
        front = np.zeros(rays.shape, dtype=bool)
        for i in range(len(us)-1):
            extent = us[i+1] - us[i]
            if abs(extent) < 1e-13:
                continue
            weight = (rays - us[i])/extent
            valid = (weight >= -1e-12) & (weight <= 1+1e-12)
            if not valid.any():
                continue
            indices = np.flatnonzero(valid)
            b = weight[indices]
            local_depth = 1/((1-b)/ts[i]+b/ts[i+1])
            closer = local_depth < depth[indices] - 1e-10
            pos = indices[closer]
            depth[pos] = local_depth[closer]
            face[pos] = i
            fraction[pos] = np.clip(b[closer]*local_depth[closer]/ts[i+1], 0, 1)
            front[pos] = extent > 0
        return depth, face, fraction, front

def centers(count):
    return (np.arange(count)+0.5)/count

def sample(image, xn, yn):
    """Bilinear lookup; coordinates are normalized to the image's outer pixel edges."""
    x = np.clip(xn*image.shape[1]-0.5, 0, image.shape[1]-1)
    y = np.clip(yn*image.shape[0]-0.5, 0, image.shape[0]-1)
    i, j = x.astype(int), y.astype(int)
    ii = np.minimum(i+1, image.shape[1]-1)
    jj = np.minimum(j+1, image.shape[0]-1)
    a, b = (x-i)[...,None], (y-j)[...,None]
    return np.rint((1-b)*((1-a)*image[j,i]+a*image[j,ii])+b*((1-a)*image[jj,i]+a*image[jj,ii])).astype('uint8')

def source_pixels(image, frame, u, v):
    """Contain the entire input at its native aspect in the central safe aperture."""
    width, height = frame.u1-frame.u0, 2*frame.vmax
    scale = min(width/image.shape[1], height/image.shape[0])
    x = (u-(frame.u0+frame.u1)/2)/(image.shape[1]*scale)+0.5
    y = 0.5-v/(image.shape[0]*scale)
    result = sample(image,x,y)
    return np.where(((x>=0)&(x<=1)&(y>=0)&(y<=1))[...,None],result,PAPER)

def ink_owners(left_seen, right_seen, face_number):
    code = left_seen.astype('uint8') + 2*right_seen.astype('uint8')
    owner = np.where(code==1, 0, np.where(code==2, 1, face_number % 2))
    return code, owner.astype('uint8')

def pixel_size(frame, longest=800):
    return (max(4, round(longest*min(1,frame.aspect))),
            max(4, round(longest*min(1,1/frame.aspect))))

def strip_x(faces, frac, cols, count):
    return (np.maximum(faces,0)*cols+np.clip(frac*cols,0.5,cols-0.5))/(cols*count)

def design(config, images):
    vertices = edges(config)
    cameras = [Camera(config[k]) for k in ('left','right')]
    frames = [cam.frame(vertices,config['height_mm']) for cam in cameras]
    cols = max(2,round(config['face_mm']*PIXELS_PER_MM))
    rows = max(2,round(config['height_mm']*PIXELS_PER_MM))
    strip = np.empty((rows,config['faces']*cols,3), dtype='uint8')
    visibility, owners = [], []
    world_y = config['height_mm']*(0.5-centers(rows))[:,None]
    for i,(a,b) in enumerate(zip(vertices,vertices[1:])):
        points = a + centers(cols)[:,None]*(b-a)
        projections = [cam.project(points) for cam in cameras]
        visible = []
        for cam,(u,_) in zip(cameras,projections):
            _, faces, _, front = cam.hit(u,vertices)
            visible.append((faces==i)&front)
        code, owner = ink_owners(visible[0],visible[1],i)
        # Where both stations can see the ink, the tilt of the panel breaks the tie.
        target = strip[:,i*cols:(i+1)*cols]
        for k,(u,depth) in enumerate(projections):
            selected = owner==k
            if selected.any():
                target[:,selected] = source_pixels(images[k],frames[k],u[selected],world_y/depth[selected])
        visibility.extend(code)
        owners.extend(owner)
    return strip,np.array(visibility),np.array(owners),cameras,frames

def view(config, strip, owners, cam, frame, station, delta=0, longest=800):
    # Maintain square pixels and the same field of view across the error sweep.
    width,height = pixel_size(frame,longest)
    u = frame.u0+centers(width)*(frame.u1-frame.u0)
    v = (1-2*centers(height))[:,None]*frame.vmax
    depth,faces,frac,front = cam.hit(u,edges(config,delta))
    with np.errstate(invalid='ignore'):
        y = np.where(np.isfinite(depth),depth,0)*v
    valid = (faces>=0)&(abs(y)<=config['height_mm']/2)
    # Sample from the hit facet only. Interpolation across a crease leaks foreign ink.
    cols = strip.shape[1]//config['faces']
    x = strip_x(faces,frac,cols,config['faces'])
    yn = 0.5-y/config['height_mm']
    pixels = sample(strip,x,yn)
    pixels = np.where(front[None,:,None],pixels,BACK)
    pixels = np.where(valid[...,None],pixels,PAPER)
    ink_owner = owners[np.minimum((x*len(owners)).astype(int),len(owners)-1)]
    metrics = {'wrong_source_pct':float(np.mean(valid & front & (ink_owner!=station))*100),
               'paper_back_pct':float(np.mean(valid & ~front)*100),
               'outside_sheet_pct':float(np.mean(~valid)*100)}
    return pixels,metrics,u,v

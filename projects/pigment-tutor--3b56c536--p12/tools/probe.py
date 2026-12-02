"""V0: can sparse texture examples separate equal-RGB centers on a new stripe phase?"""
import json
import numpy as np
from scipy.ndimage import uniform_filter
from scipy.optimize import minimize

def plate(phase):
    y, x = np.indices((48, 80))
    ink = x >= 40
    a = np.full(x.shape, 0.52)
    a[ink] += (0.18 * np.sin((y[ink] + phase) * np.pi / 2))
    return a, ink

def features(a, texture):
    mu = uniform_filter(a, 5, mode="nearest")
    std = np.maximum(uniform_filter(a*a, 5, mode="nearest") - mu*mu, 0) ** .5
    return np.stack([a, std] if texture else [a], axis=-1)

def run(texture):
    a,y = plate(0)
    b, actual = plate(1)
    f = features(a,texture)
    xx = np.concatenate([f[8:16,14],f[8:16,60]])
    yy = np.r_[np.zeros(8),np.ones(8)]
    mean, scale = xx.mean(0),xx.std(0).clip(.001)
    xx=(xx-mean)/scale
    def loss(w):
        z=xx@w[:-1]+w[-1]
        return np.mean(np.logaddexp(0,z)-yy*z)+.04*(w[:-1]@w[:-1])
    w=minimize(loss,np.zeros(xx.shape[1]+1)).x
    pred=((features(b,texture)-mean)/scale)@w[:-1]+w[-1]>=0
    return {"example_pixels":len(yy),"heldout_intersection":int((pred & actual).sum()),
            "heldout_union":int((pred | actual).sum()),"iou":float((pred&actual).sum()/(pred|actual).sum())}
if __name__ == "__main__":
    print(json.dumps({"rgb_intensity":run(False),"local_spread":run(True)},indent=2))

import numpy as np
from math import pi
dirs=np.arange(4)*pi/4
norm=np.array([np.cos(dirs),np.sin(dirs)]).T
def run(shape,angle):
    a=angle*pi/180
    rot=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
    q=norm@(rot@shape)
    widths=np.ptp(q,axis=1)
    print('2,4 direction continuous',sum(widths[::2])*pi/2,sum(widths)*pi/4)
t=np.arange(131072)*2*pi/131072
run(np.array([16*np.cos(t),4*np.sin(t)]),45)
run(np.array([[-3.5,-3.5,3.5,3.5],[-1,1,-1,1]]),-28)

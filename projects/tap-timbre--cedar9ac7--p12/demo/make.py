"""Original analytical impact for checking command flow, unrelated to the study subjects."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
sr=16000
t=np.arange(sr//2)/sr
u=np.maximum(0,t-.087)
ring=sum(a*np.sin(2*np.pi*f*u)*np.exp(-u/d) for f,a,d in [(440,.42,.07),(1190,.23,.033),(2170,.15,.014)])
strike=np.random.default_rng(4142).normal(0,.2,len(t))*np.exp(-u/.003)
wavfile.write(Path(__file__).with_name("resonator.wav"),sr,((t>=.087)*(ring+strike)*16000).astype(np.int16))

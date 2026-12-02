"""Render the specimen plate from the delivered PCM samples (optional Matplotlib)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.io import wavfile
import warnings

HERE=Path(__file__).resolve().parent
with warnings.catch_warnings():
    warnings.simplefilter("ignore", wavfile.WavFileWarning)
    _, raw=wavfile.read(HERE.parent/"examples/estuary-bank/packed.wav")
data=(raw/2**31).reshape(17,1024)
fig, (waves,partials)=plt.subplots(1,2,figsize=(9.6,4.1),width_ratios=[1.05,1.35])
fig.patch.set_facecolor("#f8f6ef")
for ax in (waves,partials):
    ax.set_facecolor("#f8f6ef")
    ax.spines[["top","right","left"]].set_visible(False)
    ax.tick_params(labelsize=8, color="#696e61")
for i in range(0,17,2):
    waves.plot(np.arange(1024)/1024, data[i]*.085+i/16, color="#225848",lw=1.1)
waves.set(yticks=[0,.375,.75,1], yticklabels=["Stopped pipe","Split reed","Brass bell","Glass whistle"],
          xlabel="Cycle phase", xlim=(0,1),xticks=[0,.25,.5,.75,1],ylim=(-.1,1.12))
waves.set_title("A cycle through the reed",loc="left",fontsize=13)
amp=2*abs(np.fft.rfft(data,axis=1))/1024
im=partials.imshow(20*np.log10(np.maximum(amp[:,1:25],1e-9)).T,origin="lower",aspect="auto",
                   extent=(-.5,16.5,.5,24.5),cmap="viridis",vmin=-45,vmax=0,
                   interpolation="nearest")
partials.set(xlabel="Bank frame", ylabel="Harmonic", xticks=[0,4,8,12,16], yticks=[1,4,8,12,16,20,24])
partials.set_title("Measured partials",loc="left",fontsize=13)
cb=fig.colorbar(im,ax=partials,pad=.04,aspect=28, ticks=[-45,-30,-15,0])
cb.set_label("dBFS peak",fontsize=8)
cb.ax.tick_params(labelsize=8)
fig.subplots_adjust(left=.145,right=.98,top=.87,bottom=.18,wspace=.38)
fig.savefig(HERE/"estuary.png",dpi=140,facecolor=fig.get_facecolor())

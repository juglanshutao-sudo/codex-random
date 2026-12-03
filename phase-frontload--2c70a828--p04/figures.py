"""Evidence figure and a shared-gain audition of two zero-reflection variants."""
import wave

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from fir import impulse

INK = "#1d2e39"
TEAL = "#00756c"
ORANGE = "#ad501b"
MUTED = "#667781"
PAPER = "#faf8f3"


def draw(out, members, prefixes, sweep, mask):
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 9.3))
    fig.subplots_adjust(left=.085, right=.972, bottom=.18, top=.80, hspace=.48, wspace=.25)
    fig.patch.set_facecolor(PAPER)
    fig.text(.085,.936,"Where does the impulse energy arrive?",size=25,color=INK,weight="bold")
    fig.text(.086,.886,"Zero reflections preserve the amplitude spectrum. Finite-grid cepstral estimates can miss the minimum-phase coefficients.",
             size=12,color=MUTED)
    for ax in axes.flat:
        ax.set_facecolor(PAPER)
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["left","bottom"]].set_color("#aab4b4")
        ax.tick_params(colors=INK,labelsize=9)
        ax.grid(axis="y",color="#d8dedb",lw=.7)
        ax.set_axisbelow(True)
    a,b,c,d = axes.flat
    labels = ["Inside roots",f"Reflected  ·  mask {mask}"]
    colors = [TEAL,ORANGE]
    for j, variant in enumerate([0,mask]):
        match = [v for v in prefixes if v["mask"] == variant]
        x = np.arange(len(match)) + (j-.5)*.18
        taps = [p["h"] for p in match]
        a.vlines(x,0,taps,color=colors[j],lw=2)
        a.scatter(x,taps,color=colors[j],s=28,marker=["o","s"][j],label=labels[j],zorder=3)
    a.axhline(0,color=INK,lw=.8)
    a.set(xlabel="Tap index k",ylabel="Coefficient",xticks=range(len(match)))
    a.legend(frameon=False,fontsize=8,loc="best")
    for item in members:
        i = item['mask']
        data = [r for r in prefixes if r['mask']==i]
        emphasis = i in (0,mask)
        color = TEAL if i==0 else ORANGE if i==mask else "#b8bfbd"
        b.step([r["k"] for r in data],[r["fraction_of_common_total"] for r in data],
               color=color,where="post",lw=2.6 if emphasis else .85,zorder=3 if emphasis else 1,
               linestyle="-" if i!=mask or not mask else "--")
    b.set(xlabel="Last tap in prefix k",ylabel="Fraction of total energy",ylim=(-.03,1.06))
    for radius,color,m in zip([.75,.98,.999,.9999],[MUTED,"#3266a2",TEAL,ORANGE],["o","s","^","D"]):
        subset=[r for r in sweep if r["radius"]==radius and r['bin_offset']==0 and r['floor']==0]
        c.plot([r["N"] for r in subset],[max(1e-16,r["coefficient_error"]) for r in subset],
               label=f"Cepstrum, r = {radius:g}",color=color,marker=m,ms=3,lw=1.6)
    algebraic = [r for r in sweep if r["radius"]==.9999 and r["bin_offset"]==0 and r["floor"]==0]
    c.plot([r["N"] for r in algebraic],[max(1e-16,r["algebraic_error"]) for r in algebraic],
           label="3-tap factor, r = 0.9999",color="#7a4587",marker="x",ms=4,lw=1.25,ls="--")
    c.axhline(1e-3,color=INK,ls=":",lw=1)
    c.set(xscale="log",yscale="log",xlabel="Amplitude samples N",ylabel="Relative coefficient error",ylim=(5e-17,1))
    c.legend(frameon=False,fontsize=8,ncol=3,loc="upper center",bbox_to_anchor=(.50,-.23),columnspacing=1.)
    for offset,floor,color,marker,style,label in [
            (0,0,TEAL,"o","-","On bin, no floor"),(.5,0,ORANGE,"s","-","Half bin, no floor"),
            (0,.001,INK,"^","--","On bin, 0.1% floor")]:
        subset=[r for r in sweep if r["radius"]==.9999 and r['bin_offset']==offset and r['floor']==floor]
        d.plot([r["N"] for r in subset],[r["coefficient_error"] for r in subset],
               color=color,marker=marker,linestyle=style,ms=3,label=label)
    d.axhline(1e-3,color=INK,ls=":",lw=1)
    d.set(xscale="log",yscale="log",xlabel="Amplitude samples N",ylabel="Relative coefficient error")
    d.legend(frameon=False,fontsize=8)
    for ax,title in zip(axes.flat,["A   Two impulse responses","B   Prefix energy across all reflections",
                                    "C   Two estimators on the same amplitudes","D   The notch shifts by half a bin  ·  r = 0.9999"]):
        ax.set_title(title,loc="left",color=INK,fontsize=13,fontweight="semibold",pad=12)
    fig.text(.086,.031,"A–B: selected filter family.    C–D: analytic conjugate pair, three taps.    Dotted line: 0.1% coefficient error.    C display floor: 10⁻¹⁶.",
             size=9,color=MUTED)
    fig.savefig(out/"phase-atlas.png",dpi=150,facecolor=PAPER)
    plt.close(fig)


def audio_example(out,groups,mask):
    rate, lag = 24000, 576
    # Short, deterministic damped packet. Non-overlapping packets isolate tap energies.
    t = np.arange(216)/rate
    packet = (np.sin(2*np.pi*920*t)+.22*np.sin(2*np.pi*1790*t))*np.exp(-t*640)
    packet *= np.sin(np.linspace(0,np.pi,len(packet)))**2
    clips=[]
    for key in [0,mask]:
        taps=impulse(groups,key)
        delayed=np.zeros((len(taps)-1)*lag+1)
        delayed[::lag]=taps
        clips.append(np.convolve(delayed,packet))
    silence=np.zeros(round(.42*rate))
    sequence=np.concatenate([silence,*[chunk for clip in clips for chunk in (clip,silence,clip,silence)]])
    gain=.9/max(abs(sequence))
    pcm=np.rint(sequence*gain*32767).astype("<i2")
    with wave.open(str(out/"before-after.wav"),"wb") as stream:
        stream.setparams((1,2,rate,len(pcm),"NONE","not compressed"))
        stream.writeframes(pcm.tobytes())
    return dict(sample_rate=rate,lag_samples=lag,packet_samples=len(packet),peak_pcm=int(max(abs(pcm))),
                frames=len(pcm),duration_seconds=len(pcm)/rate,
                energy_ratio_selected_to_minimum=float(np.dot(clips[1],clips[1])/np.dot(clips[0],clips[0])))

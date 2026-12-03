"""Rebuild the three-leaf, printable walking score from the input JSON."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np

from render import load_scores, posts, SCORES, VOICES

PAPER, INK, RED, BLUE = "#fcf8ed", "#171f23", "#ae411e", "#245975"


def write_score(files, dest):
    with PdfPages(dest,metadata={"Title":"The Singing Fence | walking score",
                                 "Author":"The Singing Fence","CreationDate":None}) as pdf:
        for p in files:
            fig = plt.figure(figsize=(11.69,8.27),facecolor=PAPER)
            def caption(x,y,words,**kw):
                fig.text(x,y,words,color=INK,**kw)
            caption(.08,.94,"THE SINGING FENCE     /     WALKING SCORE",size=9,weight="bold")
            caption(.92,.94,f"{p['slug'][:2]}     /     {p['duration']} s",size=10,ha="right")
            caption(.08,.844,p["title"],size=41,family="DejaVu Serif")
            caption(.08,.795,p["subtitle"],size=15,style="italic",family="DejaVu Serif")
            caption(.08,.728,"PLAN   /   METRES",size=9,weight="bold")
            caption(.92,.728,"▲  striker       ○  listener       |  post",ha="right",size=9)
            ax=fig.add_axes([.085,.49,.54,.205],facecolor=PAPER)
            row=np.array(posts(p))
            ax.scatter(*row.T,s=55,marker="|",lw=1.2,color=INK)
            route=np.array(p["path"])
            for i,color,marker in [(1,RED,"^"),(3,BLUE,"o")]:
                x,y=route[:,i],route[:,i+1]
                ax.plot(x,y,"-",lw=1.4,color=color)
                ax.scatter(x,y,s=32,color=color,facecolors=PAPER if i==3 else color,marker=marker,zorder=3)
                # Direction arrows near the middle of each moving route segment.
                for x0,y0,x1,y1 in zip(x,y,x[1:],y[1:]):
                    if x0!=x1 or y0!=y1:
                        a=np.array([x0,y0]); d=np.array([x1-x0,y1-y0])
                        ax.annotate("",a+.58*d,a+.40*d,arrowprops=dict(arrowstyle="->",color=color,lw=1.2))
            # Keep every timed vertex in print, including different times spent at one point.
            caption(.65,.685,"WALKING KEYFRAMES",size=8,weight="bold")
            caption(.65,.658,"time (s)    striker (x,y)      listener (x,y)",size=7.4,family="DejaVu Sans Mono")
            for n,(seconds,sx,sy,lx,ly) in enumerate(route):
                data=f"{seconds:>5.2f}     ({sx:5.2f},{sy:4.2f})     ({lx:5.2f},{ly:4.2f})"
                caption(.65,.63-n*.025,data,size=7.2,family="DejaVu Sans Mono")
            ax.set_aspect("equal",adjustable="box")
            ax.set_ylim(-1,5.4)
            ax.set_xlim(min(row[:,0].min(),route[:,[1,3]].min())-1,
                        max(row[:,0].max(),route[:,[1,3]].max())+1)
            ax.set_yticks([0,2,4])
            ax.grid(axis="x",color="#d5d0c4",lw=.55)
            ax.set_axisbelow(True)
            ax.spines[["top","right"]].set_visible(False)
            ax.tick_params(labelsize=8,length=2)
            caption(.08,.447,"PERCUSSION   /   SECONDS",size=9,weight="bold")
            caption(.92,.447,"One mark per strike. Size follows strength.",size=9,ha="right")
            st=fig.add_axes([.145,.257,.763,.147],facecolor=PAPER)
            for i,v in enumerate(VOICES):
                st.axhline(i,color="#c7c1b4",lw=.65)
                hits=[(t,a) for t,voice,a in p["hits"] if voice==v]
                st.scatter([t for t,_ in hits],[i]*len(hits),
                           s=[15+48*a*a for _,a in hits],color=RED if i%2==0 else INK,zorder=3)
            st.set(xlim=(0,p["duration"]),ylim=(-.6,3.6),yticks=range(4),yticklabels=VOICES)
            st.set_xticks(sorted(set(list(np.arange(0,p["duration"],5))+[p["duration"]])))
            st.set_xticklabels([f"{t:g}" for t in st.get_xticks()])
            st.spines[["top","left","right"]].set_visible(False)
            st.tick_params(axis="y",length=0,labelsize=9,pad=9)
            st.tick_params(axis="x",length=3,labelsize=8)
            caption(.08,.181,"PERFORMANCE CUES",size=9,weight="bold")
            for i,(t,cue) in enumerate(p["guide"]):
                caption(.08,.145-i*.033,f"{t:05.2f} s",size=9,family="DejaVu Sans Mono")
                caption(.19,.145-i*.033,cue,size=10.3)
            pdf.savefig(fig,facecolor=PAPER)
            plt.close(fig)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--score",type=Path,default=SCORES)
    cli.add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    write_score(load_scores(args.score),args.out)

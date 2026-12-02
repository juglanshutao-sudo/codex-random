"""Optional Matplotlib PNG of actual events; never a browser screenshot."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, default=12)
    args = parser.parse_args()
    if not 1 <= args.limit <= 120:
        parser.error("limit must be in [1,120]")
    if args.output.exists():
        parser.error("output exists; choose a new file")
    events = [json.loads(line) for line in (args.bundle/"events.jsonl").read_text().splitlines()]
    stats = json.loads((args.bundle/"manifest.json").read_text())["stats"]
    sends = [e for e in events if e["event"] == "transmit"][:args.limit]
    ids = {e["tx"] for e in sends}
    rows = [e for e in events if e.get("tx") in ids and e["event"] in {"transmit","arrival","packet_drop","packet_expire"}]
    position = {e["id"]: i for i,e in enumerate(rows)}
    origins = {e["tx"]: e for e in sends}
    fig, ax = plt.subplots(figsize=(12,max(7,len(rows)*.28+2.2)),dpi=120)
    fig.set_facecolor("#f7f5ee")
    ax.set_facecolor("#f7f5ee")
    ax.set_xlim(-.45,1.65)
    ax.set_ylim(len(rows)+1,-4)
    ax.axis("off")
    ax.text(-.42,-3,"WINDOW COURIER / OBSERVED EVENTS",fontsize=16,fontweight="bold",color="#242926")
    ax.text(-.42,-2,f"{stats['input_bytes']} bytes | {stats['sequence_wraps']} sequence wraps | {stats['retransmissions']} retransmissions",fontsize=10,color="#444b45")
    ax.text(-.42,-.6,"TICK / EVENT",fontsize=9,family="monospace")
    ax.text(-.06,-.6,"SENDER",fontsize=10,fontweight="bold")
    ax.text(.92,-.6,"RECEIVER",fontsize=10,fontweight="bold")
    for x in (0,1):
        ax.plot([x,x],[0,len(rows)-.5],color="#9aa39d",linewidth=.8)
    for event in rows:
        y = position[event["id"]]
        origin = origins[event["tx"]]
        sy = position[origin["id"]]
        sx,ex = (0,1) if origin["kind"] != "ACK" else (1,0)
        color = {"DATA":"#1a716c","ACK":"#a16325","FIN":"#45444f"}[origin["kind"]]
        ax.text(-.42,y+.12,f"{event['at']:4} / {event['id']:4}",fontsize=8,family="monospace")
        if event["event"] == "transmit":
            ax.plot(sx,y,"o",color=color,markersize=4)
            label = f"tx {event['tx']}: {event['kind']} e{event['epoch']}:s{event['seq']}"
        elif event["event"] == "arrival":
            if event.get("corrupted"):
                color = "#b83831"
            ax.annotate("",xy=(ex,y),xytext=(sx,sy),arrowprops={"arrowstyle":"->","color":color,"lw":1.2,"alpha":.8})
            label = f"arrive tx {event['tx']}.{event['copy']}"+(" CRC fault" if event.get("corrupted") else "")
        else:
            ax.plot([sx,.5],[sy,y],"--",color="#b83831",linewidth=1)
            ax.plot(.5,y,"x",color="#b83831",markersize=5)
            label = f"tx {event['tx']}: {event['event']}"
        ax.text(1.08,y+.12,label,fontsize=8,family="monospace")
    ax.text(-.42,len(rows)+.8,"Actual trace. Vertical position follows event order; ticks are printed. Rendered diagram, not screenshot.",fontsize=8,color="#555d56")
    fig.tight_layout(pad=1.4)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(args.output,facecolor=fig.get_facecolor())
    print(args.output)


if __name__ == "__main__":
    main()

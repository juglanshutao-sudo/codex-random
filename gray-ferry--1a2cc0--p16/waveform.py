"""Export ideal edge groups on a three-slot VCD display timebase."""
from pathlib import Path


def export_vcd(path: Path, report):
    depth = report["depth"]
    pointer_bits = depth.bit_length()
    fields = {}
    for name in ("wclk","rclk","put_valid","take","pre_full","pre_empty",
                 "wrote","read","conservative_write","conservative_read","full","empty"):
        fields[name] = 1
    for name in ("put","data_out"):
        fields[name] = 16
    for name in ("before","after","wb","rb","wg","rg","r_to_w1","r_to_w2","w_to_r1","w_to_r2"):
        fields[name] = pointer_bits
    ids = {name: f"v{i}" for i,name in enumerate(fields)}
    state = {name: 0 for name in fields}
    state.update(pre_empty=1,empty=1)
    if report["trace"] and report["trace"][-1]["t"] > (2**63-4)//3:
        raise ValueError("VCD three-slot timeline exceeds signed 64-bit viewer time")

    with path.open("w",encoding="ascii",newline="\n") as stream:
        def emit(line):
            print(line,file=stream)

        def value(name, v):
            if fields[name] == 1:
                return f"{int(v)}{ids[name]}"
            return f"b{int(v):0{fields[name]}b} {ids[name]}"

        def changes(t, samples):
            emit(f"#{t}")
            for name,v in samples.items():
                if state[name] != v:
                    emit(value(name,v))
                    state[name] = v

        emit("$version Gray Ferry $end")
        emit("$timescale 1 ns $end")
        emit("$comment t is an input label; VCD slots 3*t+1, +2, +3 are setup, edge, release. $end")
        emit("$scope module fifo $end")
        for name,width in fields.items():
            emit(f"$var wire {width} {ids[name]} {name} $end")
        emit("$upscope $end")
        emit("$enddefinitions $end")
        emit("#0")
        emit("$dumpvars")
        for name,v in state.items():
            emit(value(name,v))
        emit("$end")
        for r in report["trace"]:
            setup = 3*r["t"]+1
            changes(setup,dict(put_valid=r["put"] is not None,put=r["put"] or 0,take=r["take"],
                               pre_full=r["pre_full"],pre_empty=r["pre_empty"],before=r["before"]))
            edge = {k:r[k] for k in ("wb","rb","wg","rg","r_to_w1","r_to_w2","w_to_r1",
                                     "w_to_r2","full","empty","wrote","read","after")}
            edge.update(wclk="W" in r["edges"],rclk="R" in r["edges"],
                        conservative_write=r["put"] is not None and not r["wrote"] and r["before"]<depth,
                        conservative_read=r["take"] and not r["read"] and r["before"]>0)
            if r["read"]:
                edge["data_out"]=r["out"]
            changes(setup+1,edge)
            changes(setup+2,{k:0 for k in ("wclk","rclk","wrote","read","conservative_write","conservative_read")})

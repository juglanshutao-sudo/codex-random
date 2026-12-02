#include "arena.hpp"
#include <array>
#include <charconv>
#include <fstream>
#include <iostream>
#include <sstream>

struct Config {
    fs::path left, right, spill, output;
    U32 budget=1048576, record_max=65536, fanout=8, depth=4;
    bool trace=false;
};
const char* help = "bucketjoin LEFT RIGHT [--budget BYTES] [--record-max BYTES] [--fanout 2..32] "
                   "[--max-depth 1..8] [--tmp DIRECTORY] [--output PAIRS] [--trace]";
U32 number(const std::string& s) {
    U32 n;
    auto r = std::from_chars(s.data(),s.data()+s.size(),n);
    if (r.ec!=std::errc{} || r.ptr!=s.data()+s.size()) throw Error("invalid unsigned integer: "+s);
    return n;
}
Config parse(int argc, char** argv) {
    if (argc < 3) throw Error(help);
    Config c;
    c.left=argv[1]; c.right=argv[2];
    for (int i=3; i<argc; ++i) {
        std::string option=argv[i];
        if (option=="--trace") { c.trace=true; continue; }
        if (++i>=argc) throw Error("missing argument for "+option);
        std::string value=argv[i];
        if (option=="--budget") c.budget=number(value);
        else if (option=="--record-max") c.record_max=number(value);
        else if (option=="--fanout") c.fanout=number(value);
        else if (option=="--max-depth") c.depth=number(value);
        else if (option=="--tmp") {
            if (value.empty()) throw Error("empty temporary path");
            c.spill=value;
        }
        else if (option=="--output") {
            if (value.empty()) throw Error("empty output path");
            c.output=value;
        } else throw Error("unknown option: "+option);
    }
    if (c.fanout<2 || c.fanout>32 || !c.depth || c.depth>8 || c.budget>(1u<<30))
        throw Error("fanout, max-depth or budget outside supported range");
    if (c.spill.empty()) c.spill=fs::temp_directory_path();
    return c;
}
struct Part { fs::path path; U64 cost=0; };
struct Both { std::array<Part,2> sides; U64 smaller() const { return std::min(sides[0].cost,sides[1].cost); } };
struct Stats {
    U64 input_bytes=0, input_rows=0, nulls=0, written=0, probes=0, pairs=0;
    U64 splits=0, skew=0, scans=0, chunks=0, folded=0, additions=0;
    U32 depth=0;
};
// At most two spill writers and one input per partitioning pass.
class Writers {
    struct Slot { int id=-1; std::unique_ptr<File> file; };
    std::array<Slot,2> slots;
    unsigned next=0;
public:
    File& writer(unsigned id, const fs::path& path) {
        for (auto& s:slots) if (s.id==int(id)) return *s.file;
        auto& s=slots[next++%slots.size()];
        if (s.file) s.file->close_checked();
        s.file=std::make_unique<File>(path,O_CREAT|O_WRONLY|O_APPEND);
        s.id=int(id);
        return *s.file;
    }
    void close() { for (auto& s:slots) if (s.file) s.file->close_checked(); }
};
class Join {
    const Config& config;
    TempDir& tmp;
    Output& out;
    U64 batch_id=0;
    void log(const std::string& event) const { if (config.trace) std::cerr << event << '\n'; }
    std::vector<Both> split(const Both& src, U32 depth, bool initial) {
        ++stats.splits;
        stats.depth=std::max(stats.depth,depth);
        std::vector<Both> children(config.fanout);
        const auto id=std::to_string(batch_id++);
        for (const auto side:{0,1}) {
            for (U32 i=0; i<config.fanout; ++i)
                children[i].sides[side].path=tmp.path/(id+"-"+std::to_string(i)+"-"+std::to_string(side));
            const auto& in_path=src.sides[side].path;
            U64 row_number=0;
            try {
                File input(in_path,O_RDONLY);
                if (initial) input.enable_fifo_cancellation();
                Writers cache;
                Row r{};
                while (read_row(input,arena.scratch(),arena.record_max,r)) {
                    ++row_number;
                    arena.observe(r,false);
                    if (initial) {
                        validate(r);
                        stats.input_bytes+=r.size+4; ++stats.input_rows;
                        if (!r.body[4]) { ++stats.nulls; continue; }
                    }
                    U32 bucket=hash_key(r,depth)%config.fanout;
                    auto& part=children[bucket].sides[side];
                    write_row(cache.writer(bucket,part.path),r);
                    part.cost+=r.size+8; stats.written+=r.size+4;
                }
                cache.close();
            } catch (const std::exception& e) {
                throw Error(in_path.string()+" (completed reads "+std::to_string(row_number)+"): "+e.what());
            }
        }
        log("split depth="+std::to_string(depth)+" batch="+id+" spill_bytes_total="+std::to_string(stats.written));
        return children;
    }
    void add_matches(U32 n) {
        if (n > std::numeric_limits<U64>::max()-stats.pairs) throw Error("pair count overflow");
        if (n) ++stats.additions;
        stats.pairs += n;
    }
    void build_probe(const Both& node, bool replay) {
        const int build=node.sides[0].cost<=node.sides[1].cost ? 0 : 1;
        const Part& small=node.sides[build];
        File build_input(small.path,O_RDONLY);
        const bool compact = config.output.empty();
        U64 consumed=0;
        while (consumed<small.cost) {
            arena.reset();
            Row r{};
            while (read_row(build_input,arena.scratch(),arena.record_max,r)) {
                if (!arena.insert(r,compact,stats.folded)) { build_input.rewind_frame(r.size); break; }
                consumed+=r.size+8;
            }
            ++stats.chunks;
            if (replay) ++stats.scans;
            File probe(node.sides[1-build].path,O_RDONLY);
            while (read_row(probe,arena.scratch(),arena.record_max,r)) {
                ++stats.probes;
                if (compact) {
                    add_matches(arena.multiplicity(r));
                    continue;
                }
                arena.matches(r,[&](Row other){
                    add_matches(1);
                    if (build==0) out.pair(other,r);
                    else out.pair(r,other);
                });
            }
            log("probe replay="+std::to_string(replay)+" build_cost_consumed="+std::to_string(consumed)+
                " managed_peak_used_bytes="+std::to_string(arena.peak));
        }
    }
    void discard(const Both& node) { for (const auto& side:node.sides) if (side.cost) fs::remove(side.path); }
    void process(const Both& node, U32 depth, bool stalled) {
        const U64 cost=node.smaller();
        if (!cost) { discard(node); return; }
        if (cost<=arena.build_capacity()) build_probe(node,false);
        else if (stalled || depth>=config.depth) {
            ++stats.skew;
            log(std::string("fallback reason=")+(stalled?"no-progress":"depth-limit"));
            build_probe(node,true);
        } else {
            auto children=split(node,depth+1,false);
            discard(node);
            for (const auto& child:children) process(child,depth+1,child.smaller()==cost);
            return;
        }
        discard(node);
    }
public:
    Arena arena;
    Stats stats;
    Join(const Config& cfg, TempDir& td, Output& o) : config(cfg), tmp(td), out(o), arena(cfg.budget,cfg.record_max) {}
    void run() {
        Both root;
        root.sides[0].path=config.left; root.sides[1].path=config.right;
        auto parts=split(root,1,true);
        for (const auto& part:parts) process(part,1,false);
    }
};
U64 rss_kib() {
    std::ifstream status("/proc/self/status");
    for (std::string line; std::getline(status,line);) {
        if (line.compare(0,6,"VmHWM:")==0) {
            std::istringstream value(line.substr(6)); U64 n;
            if (value>>n) return n;
        }
    }
    return 0;
}
int main(int argc, char** argv) {
    try {
        if (argc==2 && std::string(argv[1])=="--help") { std::cout<<help<<'\n'; return 0; }
        std::signal(SIGXFSZ,SIG_IGN);
        struct sigaction handler{};
        sigemptyset(&handler.sa_mask);
        handler.sa_handler=[](int){interrupted=1;};
        if (sigaction(SIGINT,&handler,nullptr)<0 || sigaction(SIGTERM,&handler,nullptr)<0)
            fail_io("install cancellation handlers");
        auto c=parse(argc,argv);
        TempDir tmp(c.spill);
        Output out(c.output,c.left,c.right);
        Join join(c,tmp,out);
        join.run();
        tmp.clean();
        check_cancel();
        out.publish();
        auto& s=join.stats;
        auto& a=join.arena;
        std::cout<<"{\"pairs\":"<<s.pairs<<",\"input_rows\":"<<s.input_rows<<",\"input_bytes\":"<<s.input_bytes
                 <<",\"null_rows\":"<<s.nulls<<",\"split_passes\":"<<s.splits<<",\"max_split_depth\":"<<s.depth
                 <<",\"folded_build_rows\":"<<s.folded<<",\"match_additions\":"<<s.additions
                 <<",\"hash_probes\":"<<s.probes<<",\"skew_fallbacks\":"<<s.skew<<",\"replay_scans\":"<<s.scans
                 <<",\"build_chunks\":"<<s.chunks<<",\"spill_written_bytes\":"<<s.written<<",\"budget_bytes\":"<<a.budget
                 <<",\"record_max\":"<<a.record_max<<",\"head_bytes\":"<<a.head_size()<<",\"arena_capacity_bytes\":"
                 <<a.build_capacity()<<",\"reserved_bytes\":"<<a.budget<<",\"managed_peak_used_bytes\":"<<a.peak
                 <<",\"owned_io_fds_peak\":"<<peak_fds<<",\"process_vm_hwm_kib\":"<<rss_kib()<<"}\n";
        return 0;
    } catch (const std::exception& e) { std::cerr<<"bucketjoin: "<<e.what()<<'\n'; return 1; }
}

#pragma once
#include "frames.hpp"

// One allocation covers the scratch row, all hash heads and every build row.
// Native integers are copied so variable-length entries need no alignment.
class Arena {
    static constexpr U32 end = UINT32_MAX;
    std::unique_ptr<Byte[]> storage;
    U32 buckets=1, heads_bytes, capacity, used=0;
    Byte* heads;
    Byte* data;
    static U32 get(const Byte* p) { U32 v; std::memcpy(&v,p,4); return v; }
    static void put(Byte* p, U32 v) { std::memcpy(p,&v,4); }
    U32 slot(Row r) const { return U32(hash_key(r,127) & (buckets-1))*4; }
    static bool same_key(Row r, const Byte* stored) {
        return be32(stored)==r.key_size() && std::memcmp(r.body+4,stored+4,r.key_size())==0;
    }
    U32 find_count(Row r, U32 head) const {
        for (U32 off=head; off!=end; off=get(data+off))
            if (same_key(r,data+off+8)) return off;
        return end;
    }
public:
    const U32 budget, record_max;
    U32 peak=0;
    Arena(U32 bytes, U32 max_record) : budget(bytes), record_max(max_record) {
        if (bytes < 64 || max_record < 5 || max_record >= bytes)
            throw Error("invalid budget or record limit");
        U32 rest = bytes-max_record;
        while (buckets <= rest/64) buckets *= 2;
        heads_bytes = buckets*4;
        if (rest < heads_bytes) throw Error("budget too small for hash heads");
        capacity = rest-heads_bytes;
        if (capacity < U64(max_record)+8) throw Error("budget must fit scratch plus one maximum build row");
        storage = std::make_unique<Byte[]>(bytes);
        heads = storage.get()+record_max;
        data = heads+heads_bytes;
    }
    Byte* scratch() { return storage.get(); }
    U32 build_capacity() const { return capacity; }
    U32 head_size() const { return heads_bytes; }
    void reset() { used=0; std::memset(heads,0xff,heads_bytes); }
    void observe(Row r, bool hash_live) {
        peak = std::max(peak, r.size + (hash_live ? heads_bytes+used : 0));
    }
    bool insert(Row r, bool compact, U64& folded) {
        observe(r,true);
        Byte* head = heads+slot(r);
        U32 stored_bytes = r.size;
        U32 field = r.size;
        if (compact) {
            U32 off = find_count(r,get(head));
            if (off!=end) {
                U32 occurrences = get(data+off+4);
                // Start another chunk at saturation; every record is still counted.
                if (occurrences==UINT32_MAX) return false;
                put(data+off+4,occurrences+1);
                ++folded;
                return true;
            }
            stored_bytes = 4+r.key_size();
            field = 1;
        }
        if (U64(stored_bytes)+8 > capacity-used) return false;
        put(data+used,get(head));
        put(data+used+4,field);
        std::memcpy(data+used+8,r.body,stored_bytes);
        put(head,used);
        used += stored_bytes+8;
        observe(r,true);
        return true;
    }
    U32 multiplicity(Row r) {
        observe(r,true);
        U32 off = find_count(r,get(heads+slot(r)));
        return off==end ? 0 : get(data+off+4);
    }
    template<class F> void matches(Row r, F emit) {
        observe(r,true);
        for (U32 off=get(heads+slot(r)); off!=end; off=get(data+off)) {
            Row other{data+off+8,get(data+off+4)};
            if (same_key(r,other.body))
                emit(other);
        }
    }
};

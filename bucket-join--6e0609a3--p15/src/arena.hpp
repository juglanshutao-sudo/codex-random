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
    bool insert(Row r) {
        observe(r,true);
        if (U64(r.size)+8 > capacity-used) return false;
        Byte* head = heads+slot(r);
        put(data+used,get(head));
        put(data+used+4,r.size);
        std::memcpy(data+used+8,r.body,r.size);
        put(head,used);
        used += r.size+8;
        observe(r,true);
        return true;
    }
    template<class F> void matches(Row r, F emit) {
        observe(r,true);
        for (U32 off=get(heads+slot(r)); off!=end; off=get(data+off)) {
            Row other{data+off+8,get(data+off+4)};
            if (r.key_size()==other.key_size() && !std::memcmp(r.body+4,other.body+4,r.key_size()))
                emit(other);
        }
    }
};

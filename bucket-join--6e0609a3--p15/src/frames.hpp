#pragma once
#include <algorithm>
#include <cerrno>
#include <csignal>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fcntl.h>
#include <limits>
#include <memory>
#include <poll.h>
#include <sys/stat.h>
#include <stdexcept>
#include <string>
#include <system_error>
#include <unistd.h>
#include <vector>

namespace fs = std::filesystem;
using Byte = unsigned char;
using U32 = uint32_t;
using U64 = uint64_t;
using Error = std::runtime_error;
inline volatile std::sig_atomic_t interrupted = 0;
inline void check_cancel() { if (interrupted) throw Error("interrupted"); }
inline void fail_io(const std::string& action) {
    throw std::system_error(errno, std::generic_category(), action);
}
inline unsigned owned_fds = 0, peak_fds = 0;
class File {
    int fd_;
public:
    explicit File(int fd) : fd_(fd) {
        if (fd < 0) fail_io("open file");
        peak_fds = std::max(peak_fds, ++owned_fds);
    }
    File(const fs::path& path, int flags) : File(::open(path.c_str(), flags | O_CLOEXEC, 0600)) {}
    File(const File&) = delete;
    File& operator=(const File&) = delete;
    ~File() { if (fd_ >= 0) { ::close(fd_); --owned_fds; } }
    void close_checked() {
        int old = fd_; fd_ = -1; --owned_fds;
        if (::close(old) < 0) fail_io("close file");
    }
    void enable_fifo_cancellation() {
        struct stat info{};
        if (::fstat(fd_,&info)<0) fail_io("inspect input");
        if (!S_ISFIFO(info.st_mode)) return;
        int flags=::fcntl(fd_,F_GETFL);
        if (flags<0 || ::fcntl(fd_,F_SETFL,flags|O_NONBLOCK)<0) fail_io("configure FIFO");
    }
    bool read_exact(Byte* dst, size_t size, bool clean_eof = false) {
        size_t done = 0;
        while (done < size) {
            check_cancel();
            ssize_t n = ::read(fd_, dst + done, size - done);
            if (n < 0 && errno == EINTR) continue;
            if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
                // Bound the check-to-wait race if cancellation arrives just before poll.
                pollfd descriptor{fd_,POLLIN,0};
                if (::poll(&descriptor,1,100)<0 && errno!=EINTR) fail_io("poll input");
                continue;
            }
            if (n < 0) fail_io("read");
            if (!n) {
                if (clean_eof && !done) return false;
                throw Error("truncated frame");
            }
            done += static_cast<size_t>(n);
        }
        return true;
    }
    void write_exact(const Byte* src, size_t size) {
        while (size) {
            check_cancel();
            ssize_t n = ::write(fd_, src, size);
            if (n < 0 && errno == EINTR) continue;
            if (n < 0) fail_io("write");
            if (!n) throw Error("zero length write");
            src += n; size -= static_cast<size_t>(n);
        }
    }
    void rewind_frame(U32 size) {
        if (::lseek(fd_, -static_cast<off_t>(size)-4, SEEK_CUR) < 0) fail_io("seek spill file");
    }
};
inline U32 be32(const Byte* p) {
    return U32(p[0]) << 24 | U32(p[1]) << 16 | U32(p[2]) << 8 | U32(p[3]);
}
inline bool utf8(const Byte* p, size_t n) {
    for (size_t i = 0; i < n;) {
        Byte c = p[i++];
        if (c <= 0x7f) continue;
        unsigned tail = c < 0xe0 ? 1 : c < 0xf0 ? 2 : 3;
        if (c < 0xc2 || c > 0xf4 || tail > n-i) return false;
        Byte b = p[i];
        if ((c==0xe0 && b<0xa0) || (c==0xed && b>=0xa0) ||
            (c==0xf0 && b<0x90) || (c==0xf4 && b>=0x90)) return false;
        while (tail--) if ((p[i++] & 0xc0) != 0x80) return false;
    }
    return true;
}
struct Row { const Byte* body; U32 size; U32 key_size() const { return be32(body); } };
inline void validate(Row r) {
    if (r.size < 5) throw Error("row lacks typed key");
    U32 k = r.key_size();
    if (!k || k > r.size-4) throw Error("invalid key length");
    switch (r.body[4]) {
    case 0: if (k != 1) throw Error("bad null key"); break;
    case 1: if (k != 9) throw Error("bad int64 key"); break;
    case 2: if (!utf8(r.body+5,k-1)) throw Error("invalid UTF-8 key"); break;
    default: throw Error("unknown key type");
    }
    if (!utf8(r.body+4+k,r.size-4-k)) throw Error("invalid UTF-8 payload");
}
inline bool read_row(File& f, Byte* scratch, U32 cap, Row& r) {
    Byte header[4];
    if (!f.read_exact(header,4,true)) return false;
    U32 n = be32(header);
    if (n < 5 || n > cap) throw Error("frame length outside record bound");
    f.read_exact(scratch,n);
    r = {scratch,n};
    return true;
}
inline void write_row(File& f, Row r) {
    Byte h[] = {Byte(r.size>>24),Byte(r.size>>16),Byte(r.size>>8),Byte(r.size)};
    f.write_exact(h,4); f.write_exact(r.body,r.size);
}
inline U64 hash_key(Row r, unsigned salt) {
    U64 h = 14695981039346656037ULL;
    for (U32 i=0; i<r.key_size(); ++i) { h ^= r.body[4+i]; h *= 1099511628211ULL; }
    // SplitMix64 finalization decorrelates the bucket numbers used by different passes.
    h += 0x9e3779b97f4a7c15ULL * (salt+1);
    h = (h ^ (h>>30)) * 0xbf58476d1ce4e5b9ULL;
    h = (h ^ (h>>27)) * 0x94d049bb133111ebULL;
    return h ^ (h>>31);
}
inline std::vector<char> name_template(fs::path path) {
    auto s = path.string();
    std::vector<char> name(s.begin(),s.end());
    name.push_back(0);
    return name;
}
struct TempDir {
    fs::path path;
    explicit TempDir(const fs::path& parent) {
        auto name = name_template(parent/"bucketjoin-XXXXXX");
        if (!::mkdtemp(name.data())) fail_io("create temporary directory");
        path = name.data();
    }
    ~TempDir() { std::error_code ec; fs::remove_all(path,ec); }
    void clean() { fs::remove_all(path); }
};
// A failed write or malformed input must preserve any earlier result at dest.
class Output {
    fs::path dest, stage;
    std::unique_ptr<File> file;
public:
    Output(const fs::path& target, const fs::path& left, const fs::path& right) : dest(target) {
        if (dest.empty()) return;
        if (fs::is_symlink(dest)) throw Error("output is a symlink");
        if (fs::exists(dest) && (!fs::is_regular_file(dest) ||
            fs::equivalent(dest,left) || fs::equivalent(dest,right))) throw Error("invalid output destination");
        auto name = name_template(dest.parent_path()/".bucketjoin-output-XXXXXX");
        int fd = ::mkstemp(name.data());
        if (fd < 0) fail_io("create staged output");
        stage = name.data();
        file = std::make_unique<File>(fd);
    }
    ~Output() { if (!stage.empty()) { std::error_code ec; fs::remove(stage,ec); } }
    void pair(Row left, Row right) { if (file) { write_row(*file,left); write_row(*file,right); } }
    void publish() {
        if (!file) return;
        file->close_checked();
        check_cancel();
        fs::rename(stage,dest);
        stage.clear();
    }
};

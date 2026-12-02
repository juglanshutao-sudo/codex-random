// Boundary Vault profile bv-fastcdc-1. Independently implemented from Xia et al.
// Algorithm 1: the byte that triggers a content cut belongs to the NEXT chunk.
#include <array>
#include <cerrno>
#include <csignal>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <unistd.h>

namespace {
constexpr auto make_gear() {
    std::array<uint64_t, 256> out{};
    uint64_t state = 0;
    for (auto &value : out) {
        uint64_t z = (state += UINT64_C(0x9e3779b97f4a7c15));
        z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
        value = z ^ (z >> 31);
    }
    return out;
}
constexpr auto gear = make_gear();
uint64_t mask_for(unsigned bits) {
    if (bits == 11) return UINT64_C(0x0000d90003530000);
    if (bits == 13) return UINT64_C(0x0000d90303530000);
    if (bits == 15) return UINT64_C(0x0003590703530000);
    uint64_t mask = 0;
    for (unsigned j = 0; j < bits; ++j) mask |= UINT64_C(1) << (16 + j * 34 / bits);
    return mask;
}
uint64_t number(const std::string &s) {
    if (s.empty() || s.find_first_not_of("0123456789") != std::string::npos)
        throw std::runtime_error("expected an unsigned decimal integer");
    return std::stoull(s);
}
void write_all(const void *p, size_t size) {
    const auto *data = static_cast<const unsigned char *>(p);
    while (size) {
        const auto n = ::write(STDOUT_FILENO, data, size);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) throw std::runtime_error(std::string("stdout: ") + std::strerror(errno));
        data += n;
        size -= static_cast<size_t>(n);
    }
}
}

int main(int argc, char **argv) {
    try {
        std::signal(SIGPIPE, SIG_IGN);
        uint64_t minimum = 2048, average = 8192, maximum = 65536, buffer = 65536;
        unsigned normalization = 2;
        std::string mode = "fastcdc", emit = "frames";
        bool describe = false;
        for (int i = 1; i < argc; ++i) {
            std::string arg = argv[i];
            if (arg == "--describe") { describe = true; continue; }
            if (arg == "--help") {
                std::cout << "bv-chunker [--mode fastcdc|gear|fixed] [--min N] [--avg N] "
                    "[--max N] [--normalization 0..3] [--read-buffer N] "
                    "[--emit frames|boundaries] [--describe]\n"
                    "Reads binary stdin; frames are uint32 big-endian size + bytes, then 0.\n";
                return 0;
            }
            if (i + 1 >= argc) throw std::runtime_error("missing value for " + arg);
            std::string value = argv[++i];
            if (arg == "--mode") mode = value;
            else if (arg == "--emit") emit = value;
            else if (arg == "--min") minimum = number(value);
            else if (arg == "--avg") average = number(value);
            else if (arg == "--max") maximum = number(value);
            else if (arg == "--read-buffer") buffer = number(value);
            else if (arg == "--normalization") {
                auto n = number(value);
                if (n > 3) throw std::runtime_error("normalization must be 0..3");
                normalization = static_cast<unsigned>(n);
            } else throw std::runtime_error("unknown argument " + arg);
        }
        if (minimum < 64 || average < 256 || average > (1u << 20) ||
            (average & (average - 1)) || minimum > average || average > maximum ||
            maximum > (1u << 24) || buffer < 1 || buffer > (1u << 23))
            throw std::runtime_error("require 64 <= min <= power-of-two avg (256..1048576) <= max <= 16777216; buffer 1..8388608");
        if (mode != "fixed" && mode != "gear" && mode != "fastcdc")
            throw std::runtime_error("mode must be fixed, gear or fastcdc");
        if (emit != "frames" && emit != "boundaries")
            throw std::runtime_error("emit must be frames or boundaries");
        unsigned bits = 0;
        for (auto a = average; a > 1; a >>= 1) ++bits;
        const auto n = mode == "fastcdc" ? normalization : 0;
        const uint64_t small = mask_for(bits + n), large = mask_for(bits - n);
        if (describe) {
            std::cout << "{\"profile\":\"bv-fastcdc-1\",\"mode\":\"" << mode
                << "\",\"min\":" << minimum << ",\"avg\":" << average
                << ",\"max\":" << maximum << ",\"normalization\":" << normalization
                << ",\"small_mask\":\"0x" << std::hex << small
                << "\",\"large_mask\":\"0x" << large << "\"}\n";
            return 0;
        }
        std::vector<unsigned char> input(static_cast<size_t>(buffer));
        std::vector<unsigned char> chunk;
        chunk.reserve(static_cast<size_t>(maximum));
        uint64_t fingerprint = 0, offset = 0;
        auto publish = [&]() {
            if (chunk.empty()) return;
            const auto length = static_cast<uint32_t>(chunk.size());
            if (emit == "frames") {
                const unsigned char header[4] = {static_cast<unsigned char>(length >> 24),
                    static_cast<unsigned char>(length >> 16), static_cast<unsigned char>(length >> 8),
                    static_cast<unsigned char>(length)};
                write_all(header, 4);
                write_all(chunk.data(), chunk.size());
            } else {
                const auto line = std::to_string(offset) + "\t" + std::to_string(length) + "\n";
                write_all(line.data(), line.size());
            }
            offset += length;
            chunk.clear();
            fingerprint = 0;
        };
        for (;;) {
            const auto count = ::read(STDIN_FILENO, input.data(), input.size());
            if (count < 0 && errno == EINTR) continue;
            if (count < 0) throw std::runtime_error(std::string("stdin: ") + std::strerror(errno));
            if (!count) break;
            for (ssize_t i = 0; i < count; ++i) {
                const auto byte = input[static_cast<size_t>(i)];
                if (mode != "fixed" && chunk.size() >= minimum) {
                    fingerprint = (fingerprint << 1) + gear[byte];
                    if (!(fingerprint & (chunk.size() < average ? small : large))) publish();
                }
                chunk.push_back(byte);
                if (chunk.size() == (mode == "fixed" ? average : maximum)) publish();
            }
        }
        publish();
        if (emit == "frames") { const unsigned char end[4]{}; write_all(end, 4); }
        return 0;
    } catch (const std::exception &e) {
        std::cerr << "bv-chunker: " << e.what() << '\n';
        return 2;
    }
}

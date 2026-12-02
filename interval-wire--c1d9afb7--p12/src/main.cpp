#include "interval_wire.hpp"

#include <array>
#include <fstream>
#include <iostream>

int main(int argc, char** argv) {
    if (argc == 2 && std::string(argv[1]) == "--help") {
        std::cout << "Usage: interval-wire [FILE|-]\nRead vertices N, then add ID U V / del ID / ask U V / path U V.\n"
                  << "The first # starts a comment, even when adjacent to a token.\n"
                  << "Paths belong to the evaluated history; appending events can select a different valid path.\n"
                  << "Use wireproof.py issue or verify to audit certificates.\n";
        return 0;
    }
    if (argc > 2) { std::cerr << "usage: interval-wire [FILE|-]\n"; return 2; }
    std::ifstream file;
    std::istream* input = &std::cin;
    if (argc == 2 && std::string(argv[1]) != "-") {
        file.open(argv[1], std::ios::binary);
        if (!file) { std::cerr << "cannot open input file\n"; return 2; }
        input = &file;
    }
    try {
        std::string source;
        std::array<char, 8192> chunk;
        while (*input) {
            input->read(chunk.data(), chunk.size());
            if (source.size() + static_cast<std::size_t>(input->gcount()) > wire::max_bytes)
                throw wire::Invalid("input exceeds 4 MiB");
            source.append(chunk.data(), static_cast<std::size_t>(input->gcount()));
        }
        if (input->bad()) throw wire::Invalid("failed to read input");
        const auto report = wire::run(source);
        std::cout << report << std::flush;
        if (!std::cout) { std::cerr << "failed to write report\n"; return 1; }
    } catch (const wire::Invalid& e) {
        std::cerr << e.what() << '\n';
        return 2;
    }
}

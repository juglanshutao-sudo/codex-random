#include "../src/interval_wire.hpp"
#include <iostream>

int main() {
    std::string source = "vertices 2\n";
    for (int i = 0; i < 40; ++i) source += "add link 0 1\npath 0 1\ndel link\n";
    int polls = 0;
    std::string whole = wire::run(source, [&] { ++polls; return false; });
    for (int stop : {1, 35, 140, polls-1}) {
        int progress = 0;
        try {
            wire::run(source, [&] { return ++progress == stop; });
            return 1;
        } catch (const wire::Cancelled&) {}
        if (wire::run(source) != whole) return 2;
    }
    std::cout << "PASS cancellation at four checkpoints; deterministic rerun\n";
}

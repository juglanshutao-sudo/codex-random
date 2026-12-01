// Optional independent interoperability check against the public LiquidSFZ API.
#include <liquidsfz.hh>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
int main(int argc, char** argv) {
    if (argc != 5) {
        std::cerr << "usage: host_probe instrument.sfz key velocity output-f32-mono\n";
        return 2;
    }
    LiquidSFZ::Synth synth;
    synth.set_sample_rate(24000);
    synth.set_live_mode(false);
    if (!synth.load(argv[1])) return 2;
    synth.add_event_note_on(0, 0, std::atoi(argv[2]), std::atoi(argv[3]));
    float left[256], right[256];
    float* channels[] = {left, right};
    std::ofstream out(argv[4], std::ios::binary);
    for (int i = 0; i < 96; ++i) {
        synth.process(channels, 256);
        for (int j = 0; j < 256; ++j) {
            float mono = 0.5f * (left[j] + right[j]);
            out.write(reinterpret_cast<const char*>(&mono), sizeof(mono));
        }
    }
    return out ? 0 : 2;
}

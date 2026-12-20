// Run an unchanged upstream reader. Capture the buffer at its call into the DSP.
#include "SurgeStorage.h"

namespace
{
std::ofstream capture;
int calls = 0;
wt_header last{};
bool append_silence = false;
}

Wavetable::Wavetable() : size(0) {}
Wavetable::~Wavetable() = default;

bool Wavetable::BuildWT(void *data, wt_header &header, bool append)
{
    ++calls;
    last = header;
    append_silence = append;
    const size_t sample_bytes = header.flags & wtf_int16 ? 2 : 4;
    capture.write(static_cast<const char *>(data),
                  sample_bytes * header.n_samples * header.n_tables);
    return capture.good();
}

int main(int argc, char **argv)
{
    if (argc != 3)
        return 2;
    capture.open(argv[2], std::ios::binary);
    if (!capture)
        return 3;
    SurgeStorage storage;
    Wavetable wt;
#ifdef SURGE_NIGHTLY
    std::string metadata;
    const bool ok = storage.load_wt_wav_portable(argv[1], &wt, metadata);
#else
    const bool ok = storage.load_wt_wav_portable(argv[1], &wt);
#endif
    capture.close();
    if (!capture)
        return 4;
    std::cout << std::boolalpha << "{\"returned\":" << ok << ",\"build_calls\":" << calls;
    if (calls)
        std::cout << ",\"n_tables\":" << last.n_tables << ",\"n_samples\":" << last.n_samples
                  << ",\"flags\":" << last.flags << ",\"sample_mode\":"
                  << bool(last.flags & wtf_is_sample) << ",\"append_silence\":" << append_silence;
    std::cout << "}\n";
}

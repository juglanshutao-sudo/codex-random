// Stand-alone dependencies for the two pinned upstream WAVFileSupport.cpp files.
// The reader and its Wavetable ABI, flags and size limits come from the upstream files.
#pragma once
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <mutex>
#include <string>
#include <vector>
#include "Wavetable.h"

namespace fs = std::filesystem;
inline fs::path string_to_path(const std::string &s) { return fs::u8path(s); }
inline std::string path_to_string(const fs::path &p) { return p.u8string(); }

struct SurgeStorage
{
    std::mutex waveTableDataMutex;
    fs::path userDataPath;
    void refresh_wtlist() {} // used only by the upstream 1.3.4 writer
    void reportError(const std::string &msg, const std::string &title)
    {
        std::cerr << title << ": " << msg << '\n';
    }
#ifdef SURGE_NIGHTLY
    bool load_wt_wav_portable(std::string, Wavetable *, std::string &);
    std::string export_wt_wav_portable(const fs::path &, Wavetable *, const std::string &, bool);
    std::string export_wt_wav_frames_portable(const fs::path &, const std::string &, Wavetable *);
#else
    bool load_wt_wav_portable(std::string, Wavetable *);
    std::string export_wt_wav_portable(std::string, Wavetable *);
#endif
};

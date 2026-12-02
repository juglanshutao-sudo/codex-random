#pragma once

#include <cstddef>
#include <functional>
#include <stdexcept>
#include <string>

namespace wire {
inline constexpr std::size_t max_bytes = 4 * 1024 * 1024;

struct Invalid : std::runtime_error { using std::runtime_error::runtime_error; };
struct Cancelled : std::runtime_error { Cancelled() : std::runtime_error("cancelled") {} };

// A whole report is returned only after the complete history has passed validation.
// The optional callback is polled during parsing, indexing, traversal and witnesses.
std::string run(const std::string& source, const std::function<bool()>& cancelled = {});
}

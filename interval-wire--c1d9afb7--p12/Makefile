CXX ?= c++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -Wpedantic
BUILD ?= .build
CLI := $(BUILD)/interval-wire

.PHONY: all test check
all: $(CLI)

$(CLI): src/main.cpp src/interval_wire.cpp src/interval_wire.hpp
	mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) src/main.cpp src/interval_wire.cpp -o $@

$(BUILD)/cancel-test: tests/cancel.cpp src/interval_wire.cpp src/interval_wire.hpp
	mkdir -p $(BUILD)
	$(CXX) $(CXXFLAGS) tests/cancel.cpp src/interval_wire.cpp -o $@

test: $(CLI) $(BUILD)/cancel-test
	python3 tests/v0_cover.py
	python3 tests/test_history.py $(CLI)
	$(BUILD)/cancel-test

check: test
	$(CLI) examples/relay.wire | diff -u examples/relay.jsonl -

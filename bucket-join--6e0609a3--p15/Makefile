CXX ?= c++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -Wpedantic
.PHONY: all test demo
all: .build/bucketjoin
.build/bucketjoin: src/bucketjoin.cpp src/frames.hpp src/arena.hpp
	mkdir -p .build
	$(CXX) $(CXXFLAGS) src/bucketjoin.cpp -o $@
test: all
	python3 tests/check.py
demo: all
	sh examples/demo.sh

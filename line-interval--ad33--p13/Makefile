PYTHON ?= python3
CC = gcc

.PHONY: demo test verify v0

build/example: samples/main.c samples/score.c samples/score.h
	mkdir -p build
	$(CC) -O0 -gdwarf-5 -fno-pie -no-pie "-fdebug-prefix-map=$(CURDIR)=." samples/main.c samples/score.c -o $@

demo: build/example
	./build/example
	$(PYTHON) -B line_interval.py query $< $$(nm $< | awk '$$3 == "main" {print $$1}') 0

test:
	$(PYTHON) -B tests/test_decoder.py -v

verify: test
	$(PYTHON) -B tests/verify.py build/verification

v0:
	mkdir -p build/v0
	$(PYTHON) -B tests/v0.py build/v0 > build/v0/probes.txt
	cat build/v0/probes.txt

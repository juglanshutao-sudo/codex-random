#!/bin/sh
# Compile and run both sources in isolation, then compare their newly produced waves.
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
iverilog -g2012 -s top -o turnaround.vvp "$root/samples/turnaround.v"
vvp turnaround.vvp
ghdl -a --std=08 "$root/samples/turnaround.vhd"
ghdl -e --std=08 turnaround
ghdl -r --std=08 turnaround --vcd=turnaround-ghdl.vcd
python3 -B "$root/tools/compare_simulators.py" --icarus turnaround.vcd --ghdl turnaround-ghdl.vcd

"""Compare ordinary multiple inheritance in two real interpreters."""
import platform
import subprocess

Basis = type("Basis", (), {})
Left = type("Left", (Basis,), {})
Right = type("Right", (Basis,), {})
Good = type("Good", (Left, Right), {})
Mirror = type("Mirror", (Right, Left), {})
print("CPython", platform.python_version(), [item.__name__ for item in Good.__mro__])
try:
    type("Conflict", (Good, Mirror), {})
except TypeError as exc:
    print("CPython rejected inconsistent local order:", str(exc).replace("\n", " "))
else:
    raise AssertionError("CPython accepted inconsistent local order")

source = """
use strict;
use warnings;
use mro;
{ package Left; our @ISA = ('Basis'); }
{ package Right; our @ISA = ('Basis'); }
{ package Good; our @ISA = ('Left','Right'); }
{ package Mirror; our @ISA = ('Right','Left'); }
print "Perl $^V C3: ", join(' ', @{mro::get_linear_isa('Good','c3')}), "\\n";
print "Perl $^V DFS: ", join(' ', @{mro::get_linear_isa('Good','dfs')}), "\\n";
{ package Conflict; our @ISA = ('Good','Mirror'); }
eval { mro::get_linear_isa('Conflict','c3') };
die "unexpected acceptance" unless $@;
print "Perl conflict: $@";
"""
print(subprocess.run(["perl", "-e", source], check=True, capture_output=True, text=True).stdout, end="")

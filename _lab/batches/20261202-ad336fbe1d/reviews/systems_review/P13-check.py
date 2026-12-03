"""Pass the project directory. Builds discarded and live code with both compilers."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]).resolve()
cli = [sys.executable, "-B", str(project / "line_interval.py")]
source = """__attribute__((noinline)) int used(int x) {
    return x + 1;
}
__attribute__((noinline)) int dropped(int x) {
    return x * 2;
}
int main(void) {
    return used(0) - 1;
}
"""

def cmd(*argv, show=True):
    result = subprocess.run(argv, text=True, capture_output=True)
    if show:
        print("$", *argv, "[rc=%d]" % result.returncode)
        print(result.stdout, end="")
        print(result.stderr, end="")
    return result

with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    (tmp / "link.c").write_text(source)
    for cc in ("gcc", "clang"):
        binary = tmp / (cc + ".elf")
        cmd(cc, "-gdwarf-5", "-O0", "-ffunction-sections", "-Wl,--gc-sections",
            "-no-pie", str(tmp / "link.c"), "-o", str(binary)).check_returncode()
        cmd(str(binary)).check_returncode()
        sym = cmd("nm", "-n", str(binary), show=False).stdout.splitlines()
        print("nm used, dropped, main:", [s for s in sym if s.split()[-1] in ("used", "dropped", "main")])
        live = next(s.split()[0] for s in sym if s.endswith(" used"))
        headers = cmd("readelf", "-lW", str(binary), show=False).stdout
        print("program headers\n" + "\n".join(l for l in headers.splitlines() if "LOAD" in l))
        dump = cmd("llvm-dwarfdump", "--debug-line", str(binary), show=False).stdout
        print("llvm-dwarfdump rows\n" + "\n".join(l for l in dump.splitlines() if l.startswith("0x")))
        probes = ("0", "1", "5", "b", "e", live)
        cmd(*cli, "query", str(binary), *probes)
        cmd("addr2line", "-e", str(binary), *probes)
        cmd(*cli, "query", str(binary), "nothex")
    asm = tmp / "zero.o"
    zero = tmp / "zero"
    cmd("as", str(project / "samples/boundaries.s"), "-o", str(asm)).check_returncode()
    cmd("ld", "-Ttext=0", str(asm), "-o", str(zero)).check_returncode()
    headers = cmd("readelf", "-lW", str(zero), show=False).stdout
    print("legitimate zero link: " + "\n".join(l for l in headers.splitlines() if "LOAD" in l))
    cmd(*cli, "query", str(zero), "0", "3", "4", "8", "b")

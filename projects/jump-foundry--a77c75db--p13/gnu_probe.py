"""Optional corroboration: compare branch-width decisions with GNU as for x86."""
from pathlib import Path
import subprocess
import tempfile

from assembler import assemble
from machine import decode


CASES = {
    "forward+127": ["jmp T", ".pad 127", "T: halt"],
    "forward+128": ["jmp T", ".pad 128", "T: halt"],
    "backward-128": ["T: .pad 126", "jmp T"],
    "backward-129-at-short": ["T: .pad 127", "jmp T"],
    "cascade": ["jmp near", "jmp far", ".pad 125", "near: nop", ".pad 130", "far: halt"],
}


def gnu_branches(source, directory):
    asm, obj, raw = [directory / ("fixture." + ext) for ext in ("s", "o", "bin")]
    native = source.replace(".pad ", ".space ").replace("halt", "hlt")
    lines = [line + ", 0x90" if ".space" in line else line for line in native.splitlines()]
    asm.write_text(".text\n" + "\n".join(lines) + "\n")
    subprocess.run(["as", "--32", "-o", obj, asm], check=True)
    subprocess.run(["objcopy", "-O", "binary", "-j", ".text", obj, raw], check=True)
    code = raw.read_bytes()
    pc = 0
    branches = []
    while pc < len(code):
        opcode = code[pc]
        if opcode in (0x90, 0xF4):
            pc += 1
            continue
        if opcode not in (0xEB, 0xE9):
            raise ValueError(f"unexpected x86 opcode {opcode:#x} at {pc}")
        width = 2 if opcode == 0xEB else 5
        delta = int.from_bytes(code[pc + 1:pc + width], "little", signed=True)
        branches.append(("short" if width == 2 else "long", pc, delta))
        pc += width
    return branches


if __name__ == "__main__":
    print(subprocess.check_output(["as", "--version"], text=True).splitlines()[0])
    with tempfile.TemporaryDirectory() as tmp:
        for case, lines in CASES.items():
            source = "\n".join(lines)
            ours = [("short" if ins.size == 2 else "long", ins.pc, ins.operand)
                    for ins in decode(assemble(source).code) if ins.name == "jmp"]
            native = gnu_branches(source, Path(tmp))
            if [width for width, _, _ in ours] != [width for width, _, _ in native]:
                raise SystemExit(f"{case}: branch width decisions differ")
            print(f"{case:23} foundry={ours}  x86={native}")

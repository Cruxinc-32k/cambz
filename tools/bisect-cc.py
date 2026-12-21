"""Find which functions of a module Acorn's C compiler fails on.

Compiles the module's declarations alone, then with each function in turn (or
groups of N), on the machine that `KEEP=1 tools/try-cc.sh` left running at the
Panos prompt in adfs::0.$.cambz, with the source installed there.

    tools/beebium.sh python tools/bisect-cc.py src/input.c [N]

A function is recognised in ITF's style: a line of the return type, then a line
`name ( parameters )`, at the start of the line. Each compile is reported with
its result code and the compiler's complaint. A compile that runs out of time
is stopped with ESCAPE; later results on that machine are then doubtful.
"""
import pathlib, re, subprocess, sys

root_dirpath = pathlib.Path(__file__).resolve().parent.parent
work_dirpath = root_dirpath / "build" / "bisect"
work_dirpath.mkdir(parents=True, exist_ok=True)
TIMEOUT = "600"          # emulated seconds
NAME = "bis"             # the probe's name on Panos: bis-c


def console(*argv):
    result = subprocess.run([str(root_dirpath / "tools/console.sh"), *argv],
                            capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr


def split(text):
    """The declarations, then (name, text) for each function."""
    lines = text.splitlines(keepends=True)
    starts = []
    for i, line in enumerate(lines):
        if re.match(r"^[A-Za-z_]\w*\s*\([\w, ]*\)\s*$", line) and i > 0 \
                and re.match(r"^[A-Za-z_][\w \t*]*$", lines[i - 1]):
            starts.append(i - 1)
    if not starts:
        return text, []
    ends = starts[1:] + [len(lines)]
    head = "".join(lines[:starts[0]])
    functions = []
    for s, e in zip(starts, ends):
        name = re.match(r"\w+", lines[s + 1]).group()
        functions.append((name, "".join(lines[s:e])))
    return head, functions


def compiles(text):
    """Compile the text on Panos. Returns (result code, complaint)."""
    filepath = work_dirpath / f"{NAME}.c"
    filepath.write_text(text)
    console("rm", f"{NAME}-c")
    code, out = console("put", str(filepath), "--as", f"{NAME}-c")
    if code != 0:
        return "put failed", out.strip()
    console("run", f"copy dfs::0.{NAME}-c -to {NAME}-c -force", "--prompt", "->")
    code, out = console("run", f"cc {NAME}", "--prompt", "->", "--timeout", TIMEOUT)
    if code == 2:
        console("escape")
        console("run", "", "--prompt", "->", "--timeout", "60")
        return "TIMEOUT", ""
    complaint = "\n".join(l for l in out.splitlines()
                          if l.strip() and not l.startswith(("cc ", "Product:", "->")))
    _, status = console("run", "show var cli$resultcode", "--prompt", "->")
    m = re.search(r'"(16_[0-9A-F]+)"', status)
    return (m.group(1) if m else "?"), complaint


if __name__ == "__main__":
    head, functions = split(pathlib.Path(sys.argv[1]).read_text())
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    code, complaint = compiles(head)
    print(f"{len(functions)} functions; declarations alone: {code} {complaint}", flush=True)
    for i in range(0, len(functions), size):
        group = functions[i:i + size]
        code, complaint = compiles(head + "".join(t for _, t in group))
        mark = "ok  " if code == "16_0" else "FAIL"
        print(f"{mark} {' '.join(n for n, _ in group)}: {code} {complaint}", flush=True)

"""List the places where Acorn's C compiler may compile a program differently.

1. Unsigned shorts.

cc 1.6 widens an unsigned short with its sign when it passes one as an argument
and when it switches on one (see c/compiler-faults.md in the acorn-32016-notes
repository): 0xFF00 arrives as -256. An argument is safe when the function's
parameter is itself an unsigned short, because the callee cuts the value back
to 16 bits.

2. The value of a postfix ++ or -- on an unsigned short ("c = n--", "while
(n--)") makes the second pass fail: "LLBE fails -- program failure in module
pass2/Amap". As a statement of its own ("n--;") it is right.

3. A constant division or remainder with an unsigned side, such as
"((unsigned short)6)/3", makes the second pass fail: "LLBE fails -- program
failure in module pass2/C-op". The same at run time is right.

4. A call through an element of an array of function pointers, such as
"(*jmp_op1[n])(x)", makes the second pass fail ("pass2/Not in use", "pass2/
Register not claimed") or run out of heap. Through a pointer variable it is
right: "f = jmp_op1[n] ; (*f)(x)", and so is a call through a structure member.

5. Right shifts. ">>" on a negative int or long is a logical shift in cc 1.6,
where most compilers shift in the sign.

    python3 tools/audit-acorn-c.py [--panos] [FILE.c...]       default: src/*.c

It reads clang's syntax tree of each file, compiled as the host build is
("-DHOST") or, with --panos, as the Panos build is ("-DPANOS_CHECK"), and
prints:

  call     an unsigned short passed to a parameter that is not one, or to a
           function defined nowhere in the files (printf, a library function)
  pointer  a function called through a pointer (an opcode table, PrintChar),
           which passes unsigned shorts, with a parameter that is not one
  switch   a switch on an unsigned short, with the case values over 0x7FFF
  postfix  the value of n++ or n-- on an unsigned short is used
  divide   a constant "/" or "%" with an unsigned side
  indirect a call through an element of an array
  shift    ">>" or ">>=" whose left side is signed, so may be negative

Each line is FILE:LINE, what was found, and the expression.
"""
import json, pathlib, subprocess, sys

root_dirpath = pathlib.Path(__file__).resolve().parent.parent
PANOS = False            # set by --panos
USHORT = "unsigned short"
CLANG_FLAGS = ["-std=gnu89", "-funsigned-char", "-w", "-Wno-return-type", "-DHOST", "-fsyntax-only",
               "-Xclang", "-ast-dump=json"]


def sdk_flags():
    try:
        sdk = subprocess.run(["xcrun", "--sdk", "macosx", "--show-sdk-path"],
                             capture_output=True, text=True, check=True).stdout.strip()
        return ["-isysroot", sdk]
    except (OSError, subprocess.CalledProcessError):
        return []


def ast(filepath):
    flags = [("-DPANOS_CHECK" if f == "-DHOST" and PANOS else f) for f in CLANG_FLAGS]
    out = subprocess.run(["/usr/bin/clang", *sdk_flags(), *flags, str(filepath)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def walk(node, parents=()):
    yield node, parents
    for child in node.get("inner", []):
        yield from walk(child, parents + (node,))


def qualtype(node):
    t = node.get("type", {})
    return t.get("desugaredQualType", t.get("qualType", ""))


def unpromoted(node):
    """The type of an expression before C's implicit conversions."""
    while node.get("kind") in ("ImplicitCastExpr", "ParenExpr") and node.get("inner"):
        node = node["inner"][0]
    return qualtype(node)


_last_line = [0]


def _track(loc):
    """Follow clang's line numbers, which it prints only when they change."""
    if not loc:
        return None
    loc = loc.get("expansionLoc", loc)
    if "line" in loc:
        _last_line[0] = loc["line"]
        return loc["line"]
    return None


def line_of(node):
    """The line of a node; call it for every node, in the order of the tree."""
    rng = node.get("range", {})
    line = _track(node.get("loc")) or _track(rng.get("begin")) or _last_line[0]
    _track(rng.get("end"))
    return line


def text_of(filepath, line):
    lines = pathlib.Path(filepath).read_text(errors="replace").splitlines()
    return lines[line - 1].strip() if 0 < line <= len(lines) else ""


def constant(node):
    """Whether an expression is made only of numbers, casts and operators."""
    for n, _ in walk(node):
        kind = n.get("kind")
        if kind == "DeclRefExpr" and n.get("referencedDecl", {}).get("kind") != "EnumConstantDecl":
            return False
        if kind in ("CallExpr", "ArraySubscriptExpr", "MemberExpr", "StringLiteral"):
            return False
        if kind == "UnaryOperator" and n.get("opcode") in ("*", "&", "++", "--"):
            return False
    return True


def unsigned_side(node):
    """Whether an operand is unsigned before the promotions, or holds a cast
    to an unsigned type (a cast to unsigned char is safe)."""
    for n, _ in walk(node):
        t = qualtype(n) if n.get("kind") in ("CStyleCastExpr", "IntegerLiteral") else ""
        if t in ("unsigned short", "unsigned int", "unsigned long"):
            return True
    return False


def _callee_kind(call):
    node = call["inner"][0]
    while node.get("kind") in ("ImplicitCastExpr", "ParenExpr") or (
            node.get("kind") == "UnaryOperator" and node.get("opcode") == "*"):
        node = node["inner"][0]
    return node.get("kind")


def callee_name(call):
    node = call["inner"][0]
    while node.get("inner") and node.get("kind") != "DeclRefExpr":
        node = node["inner"][0]
    return node.get("referencedDecl", {}).get("name")


def main(filepaths):
    definitions = {}         # function name: [parameter types]
    calls = []               # (file, line, callee, [unpromoted argument types])
    switches = []            # (file, line, [case values over 0x7FFF])
    taken = {}               # function whose address is taken: (file, line)
    shifts = []              # (file, line, type of the left side)
    postfixes = []           # (file, line, operator)
    divides = []             # (file, line, operator)
    indirects = []           # (file, line, kind of the callee)
    for filepath in filepaths:
        tree = ast(filepath)
        for node, parents in walk(tree):
            line = line_of(node)
            if node.get("kind") == "FunctionDecl" and any(
                    c.get("kind") == "CompoundStmt" for c in node.get("inner", [])):
                params = [qualtype(c) for c in node["inner"] if c.get("kind") == "ParmVarDecl"]
                definitions[node["name"]] = params
            elif (node.get("kind") == "DeclRefExpr"
                  and node.get("referencedDecl", {}).get("kind") == "FunctionDecl"):
                parent = parents[-1] if parents else {}
                grandparent = parents[-2] if len(parents) > 1 else {}
                called = (parent.get("kind") == "ImplicitCastExpr"
                          and grandparent.get("kind") == "CallExpr"
                          and grandparent["inner"][0] is parent)
                if not called:
                    taken.setdefault(node["referencedDecl"]["name"], (filepath, line))
            elif (node.get("kind") == "UnaryOperator" and node.get("isPostfix")
                  and qualtype(node["inner"][0]) == USHORT):
                parent = parents[-1] if parents else {}
                # Unused: a statement of its own, or the first or third part
                # of a for (clang's ForStmt holds init, a variable, cond, inc, body)
                unused = parent.get("kind") == "CompoundStmt" or (
                    parent.get("kind") == "ForStmt"
                    and any(parent["inner"][k] is node for k in (0, 3)))
                if not unused:
                    postfixes.append((filepath, line, node["opcode"]))
            elif (node.get("kind") == "BinaryOperator" and node.get("opcode") in ("/", "%")
                  and constant(node) and any(unsigned_side(c) for c in node["inner"])):
                divides.append((filepath, line, node["opcode"]))
            elif (node.get("kind") in ("BinaryOperator", "CompoundAssignOperator")
                  and node.get("opcode") in (">>", ">>=")):
                left = node["inner"][0]
                # The left side as C sees it, after the integer promotions
                promoted = qualtype(left)
                if not promoted.startswith("unsigned") and unpromoted(left) not in (
                        "unsigned short", "unsigned char", "char"):
                    shifts.append((filepath, line, unpromoted(left)))
            elif node.get("kind") == "CallExpr" and _callee_kind(node) == "ArraySubscriptExpr":
                indirects.append((filepath, line, _callee_kind(node)))
                calls.append((filepath, line, callee_name(node),
                              [unpromoted(a) for a in node["inner"][1:]]))
            elif node.get("kind") == "CallExpr":
                args = [unpromoted(a) for a in node["inner"][1:]]
                calls.append((filepath, line, callee_name(node), args))
            elif node.get("kind") == "SwitchStmt":
                if unpromoted(node["inner"][0]) == USHORT:
                    big = []
                    for inner, _ in walk(node):
                        if inner.get("kind") == "CaseStmt":
                            for v, _ in walk(inner["inner"][0]):
                                if v.get("kind") == "ConstantExpr" and "value" in v:
                                    if int(v["value"]) > 0x7FFF:
                                        big.append(hex(int(v["value"])))
                                    break
                    switches.append((filepath, line, big))

    found = 0
    for filepath, line, callee, args in calls:
        params = definitions.get(callee)
        for i, arg in enumerate(args):
            if arg != USHORT:
                continue
            param = params[i] if params is not None and i < len(params) else None
            if param == USHORT:
                continue
            where = f"parameter {i + 1} is {param}" if param else f"argument {i + 1} to a function not defined here"
            print(f"{filepath}:{line}: call {callee}: {where}: {text_of(filepath, line)}")
            found += 1
    # Calls through pointers (the opcode tables, PrintChar) pass unsigned shorts
    for name, (filepath, line) in sorted(taken.items()):
        params = definitions.get(name, [])
        odd = [f"{i + 1} is {t}" for i, t in enumerate(params) if t != USHORT and "*" not in t]
        if odd:
            print(f"{filepath}:{line}: pointer to {name}: parameter {', '.join(odd)}")
            found += 1
    for filepath, line, big in switches:
        cases = f"cases over 0x7FFF: {', '.join(big)}" if big else "no case over 0x7FFF"
        print(f"{filepath}:{line}: switch on unsigned short, {cases}: {text_of(filepath, line)}")
        found += 1
    for filepath, line, op in postfixes:
        print(f"{filepath}:{line}: postfix {op} on unsigned short: {text_of(filepath, line)}")
        found += 1
    for filepath, line, op in divides:
        print(f"{filepath}:{line}: constant {op} with an unsigned side: {text_of(filepath, line)}")
        found += 1
    for filepath, line, kind in indirects:
        what = "an array element" if kind == "ArraySubscriptExpr" else "a structure member"
        print(f"{filepath}:{line}: call through {what}: {text_of(filepath, line)}")
        found += 1
    for filepath, line, kind in shifts:
        print(f"{filepath}:{line}: shift of {kind}: {text_of(filepath, line)}")
        found += 1
    print(f"{found} found", file=sys.stderr)


if __name__ == "__main__":
    PANOS = "--panos" in sys.argv[1:]
    args = [a for a in sys.argv[1:] if a != "--panos"] or sorted(str(p.relative_to(root_dirpath)) for p in (root_dirpath / "src").glob("*.c"))
    main(args)

"""Rewrite C source so that Acorn's cc 1.6 compiles its unsigned shorts right.

cc 1.6 widens an unsigned short with its sign (MOVXWD) in several places where
it should not, and does nothing for a cast of one to short (see PORTING.md):

  if ( g == 0xFFFF )          false for g = 0xFFFF: g is taken as -1
  if ( g < m )                true for g = 0xFFFF, m = 1
  (signed_word)g              65535, not -1, unless stored in a short
  f ( g )                     f receives -1 unless its parameter is a word
  switch ( g )                switches on -1

This tool makes these edits, which the compiler gets right and which change
nothing on the host:

  sign     (signed_word)x      ->  SIGNED_WORD(x), a sign extension by hand,
                                   where x is not a short already
  compare  g < m               ->  (int)(g) < (int)(m), for each side that is
                                   an unsigned short; == and != between two of
                                   them (not constants such as ((word)0xFFFF)),
                                   or with a constant under 0x8000, are
                                   right and left alone, and so is a constant
                                   under 0x8000 itself
  call     f ( g )             ->  f ( (int)(g) ), where f's parameter is not
                                   an unsigned short or f is not defined here
  narrow   (word)e, (byte)e    ->  (word)(e & 0xFFFF), (byte)(e & 0xFF), where
                                   e is wider: cc 1.6 drops a narrowing cast,
                                   as a value too, so (byte)256 is 256
  switch   switch ( g )        ->  switch ( (int)(g) )
  return   return ( g ) ;      ->  return ( (int)(g) ) ; in a function that
                                   returns an int, not an unsigned short

    python3 tools/fix-acorn-c.py [--dry-run] [--panos] [FILE.c...]   default: src/*.c

It reads the source as the host build does ("-DHOST"), or, with --panos, the
code for Panos instead ("-DPANOS_CHECK", which machine.h needs to leave out
Acorn's "asm"). Run it both ways.

It edits only text in the .c files, never inside a macro, and lists each place
it could not edit, for a person to look at. Run it until it finds nothing.
"""
import json, pathlib, re, subprocess, sys

root_dirpath = pathlib.Path(__file__).resolve().parent.parent
USHORT = "unsigned short"
SHORTS = ("short", "signed char", "char", "unsigned char")
WIDTH = {"char": 8, "signed char": 8, "unsigned char": 8, "short": 16, USHORT: 16,
         "int": 32, "unsigned int": 32, "long": 32, "unsigned long": 32}
MASK = {8: "0xFF", 16: "0xFFFF"}
CLANG_FLAGS = ["-std=gnu89", "-funsigned-char", "-w", "-Wno-return-type", "-DHOST",
               "-fsyntax-only", "-Xclang", "-ast-dump=json"]


def sdk_flags():
    try:
        sdk = subprocess.run(["xcrun", "--sdk", "macosx", "--show-sdk-path"],
                             capture_output=True, text=True, check=True).stdout.strip()
        return ["-isysroot", sdk]
    except (OSError, subprocess.CalledProcessError):
        return []


def ast(filepath, panos=False):
    flags = [("-DPANOS_CHECK" if f == "-DHOST" and panos else f) for f in CLANG_FLAGS]
    out = subprocess.run(["/usr/bin/clang", *sdk_flags(), *flags, str(filepath)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


class Locations:
    """clang's JSON names a location's file and line only when they change from
    the location printed before it, so follow every location in order."""

    def __init__(self, main_filepath):
        self.main = str(main_filepath)
        self.file = None
        self.line = 0

    def _one(self, loc):
        """(offset, token length, in the main file, line) or None in a macro."""
        if not loc:
            return None
        macro = "spellingLoc" in loc or "expansionLoc" in loc
        for part in ("spellingLoc", "expansionLoc"):
            if part in loc:
                self._note(loc[part])
        if not macro:
            self._note(loc)
        if macro or "offset" not in loc:
            return None
        return (loc["offset"], loc.get("tokLen", 0), self.file == self.main, self.line)

    def _note(self, loc):
        if "file" in loc:
            self.file = str(pathlib.Path(loc["file"]).resolve())
        if "line" in loc:
            self.line = loc["line"]

    def visit(self, node):
        """Note a node's locations; return (start, end, line) of its text in
        the main file, or None if it is in a macro or a header."""
        self._one(node.get("loc"))
        rng = node.get("range", {})
        begin = self._one(rng.get("begin"))
        end = self._one(rng.get("end"))
        if not begin or not end or not begin[2] or not end[2]:
            return None
        return (begin[0], end[0] + end[1], begin[3])


def qualtype(node):
    t = node.get("type", {})
    return t.get("desugaredQualType", t.get("qualType", ""))


def strip(node):
    while node.get("kind") in ("ImplicitCastExpr", "ParenExpr") and node.get("inner"):
        node = node["inner"][0]
    return node


def unpromoted(node):
    return qualtype(strip(node))


def constant_value(node):
    """The value of a constant made of literals, casts and + - * /, or None."""
    node = strip(node)
    kind = node.get("kind")
    if kind in ("IntegerLiteral", "CharacterLiteral"):
        return int(node.get("value", 0))
    if kind == "CStyleCastExpr":
        return constant_value(node["inner"][0])
    if kind == "BinaryOperator" and node.get("opcode") in ("+", "-", "*", "/"):
        a, b = (constant_value(c) for c in node["inner"])
        if a is None or b is None or (node["opcode"] == "/" and b == 0):
            return None
        return {"+": a + b, "-": a - b, "*": a * b, "/": a // b if b else 0}[node["opcode"]]
    return None


def fits(node, width):
    """A constant that the narrowing cast would not change, or a value masked
    to fit already, such as "e & 0xFF"."""
    value = constant_value(node)
    if value is not None:
        return 0 <= value < (1 << width)
    node = strip(node)
    if node.get("kind") == "BinaryOperator" and node.get("opcode") == "&":
        return any(fits(side, width) for side in node["inner"])
    return False


def small_constant(node):
    """A constant from 0 to 0x7FFF, which compares right with == and !=."""
    value = constant_value(node)
    return value is not None and 0 <= value < 0x8000


def callee_name(call):
    node = call["inner"][0]
    while node.get("inner") and node.get("kind") != "DeclRefExpr":
        node = node["inner"][0]
    return node.get("referencedDecl", {}).get("name")


def definitions_in(trees):
    """Every function defined in the files: [parameter types]."""
    found = {}
    for tree in trees:
        for node in tree.get("inner", []):
            inner = node.get("inner", [])
            if node.get("kind") == "FunctionDecl" and any(c.get("kind") == "CompoundStmt" for c in inner):
                found[node["name"]] = [qualtype(c) for c in inner if c.get("kind") == "ParmVarDecl"]
    return found


def find(filepath, tree, definitions):
    """Edits as (start, end, before, after, kind, line), and the places that
    need one but are in a macro."""
    where = Locations(pathlib.Path(filepath).resolve())
    spans = {}            # id(node): (start, end, line)
    lines = {}            # id(node): the line it is on, macro or not
    here = {}             # id(node): whether it is in this file, not a header
    wanted = []           # (kind, node to wrap, wrapper, the node it is for)

    def walk(node):
        spans[id(node)] = where.visit(node)
        lines[id(node)] = where.line
        here[id(node)] = where.file == where.main
        kind = node.get("kind")
        inner = node.get("inner", [])
        # The value as returned, after any conversion to the function's type
        if kind == "ReturnStmt" and inner and qualtype(inner[0]) != USHORT \
                and unpromoted(inner[0]) == USHORT and not small_constant(inner[0]):
            wanted.append(("return", inner[0], "(int)", node))
        elif (kind == "CStyleCastExpr" and qualtype(node) in (USHORT, "unsigned char", "char")
              and WIDTH.get(unpromoted(inner[0]), 0) > WIDTH[qualtype(node)]
              and not fits(inner[0], WIDTH[qualtype(node)])):
            wanted.append(("narrow", inner[0], MASK[WIDTH[qualtype(node)]], node))
        elif kind == "CStyleCastExpr" and qualtype(node) == "short" and unpromoted(inner[0]) not in SHORTS:
            wanted.append(("sign", node, None, node))
        elif kind == "BinaryOperator" and node.get("opcode") in ("<", ">", "<=", ">=", "==", "!="):
            left, right = inner[0], inner[1]
            for side, other in ((left, right), (right, left)):
                # A constant is folded, not widened, so only a variable side
                # needs the cast
                if unpromoted(side) != USHORT or constant_value(side) is not None:
                    continue
                # Two unsigned shorts are widened alike, but a constant such as
                # ((word)0xFFFF) is not widened at all
                if node["opcode"] in ("==", "!=") and (small_constant(other) or (
                        unpromoted(other) == USHORT and constant_value(other) is None)):
                    continue
                wanted.append(("compare", side, "(int)", node))
        elif kind == "CallExpr":
            wanted.append(("call?", node, None, node))
        elif kind == "SwitchStmt" and unpromoted(inner[0]) == USHORT:
            wanted.append(("switch", inner[0], "(int)", node))
        for child in inner:
            walk(child)

    walk(tree)

    edits, missed = [], []
    text = pathlib.Path(filepath).read_text()
    for kind, node, wrapper, owner in wanted:
        if kind == "call?":
            params = definitions.get(callee_name(node))
            for i, arg in enumerate(node["inner"][1:]):
                if unpromoted(arg) != USHORT or small_constant(arg):
                    continue
                if params is not None and i < len(params) and params[i] == USHORT:
                    continue
                span = spans.get(id(strip(arg))) or spans.get(id(arg))
                line = (spans.get(id(node)) or (0, 0, 0))[2]
                if span:
                    edits.append((span[0], span[1], "(int)(", ")", "call", span[2]))
                else:
                    missed.append(("call", line, callee_name(node)))
            continue
        if kind == "sign":
            span = spans.get(id(node))
            operand = node["inner"][0]
            ospan = spans.get(id(strip(operand))) or spans.get(id(operand))
            if span and ospan and re.fullmatch(r"\(\s*signed_word\s*\)\s*", text[span[0]:ospan[0]]):
                # (signed_word) x  ->  SIGNED_WORD( x )
                edits.append((span[0], ospan[0], "SIGNED_WORD(", "", "sign", span[2]))
                edits.append((ospan[1], ospan[1], ")", "", "sign", span[2]))
            else:
                missed.append(("sign", (span or spans.get(id(owner)) or (0, 0, where.line))[2], ""))
            continue
        if kind == "narrow":
            # The cast's operand as written, parentheses and all
            span = spans.get(id(node)) or spans.get(id(strip(node)))
            if span:
                edits.append((span[0], span[1], "(", " & " + wrapper + ")", kind, span[2]))
            elif here.get(id(owner)):
                missed.append((kind, lines.get(id(owner), 0), ""))
            continue
        span = spans.get(id(strip(node))) or spans.get(id(node))
        if span:
            edits.append((span[0], span[1], wrapper + "(", ")", kind, span[2]))
        else:
            if here.get(id(owner)):
                missed.append((kind, lines.get(id(owner), 0), ""))
    return edits, missed


def apply(filepath, edits):
    """Apply the edits from the end of the file back, so that the offsets of
    those still to do hold, and nested ones compose: at one offset, closing
    texts go before opening ones, an inner closing text before an outer one,
    and an outer opening text before an inner one."""
    text = pathlib.Path(filepath).read_text()
    ops = []              # (offset, sort key, end, new text)
    for start, end, before, after, kind, line in edits:
        length = end - start
        if kind == "sign" and before == "SIGNED_WORD(":
            ops.append((start, (2, 0), end, before))       # replaces "(signed_word)"
        elif kind == "sign":
            ops.append((start, (0, 0), start, before))     # its closing ")"
        else:
            ops.append((start, (1, -length), start, before))
            ops.append((end, (0, length), end, after))
    # Done last means first in the text, so sort the other way round
    ops.sort(key=lambda op: (op[0], op[1]), reverse=True)
    for start, key, end, new in ops:
        text = text[:start] + new + text[end:]
    pathlib.Path(filepath).write_text(text)


def main(argv):
    dry = "--dry-run" in argv
    panos = "--panos" in argv
    filepaths = [a for a in argv if a not in ("--dry-run", "--panos")] or sorted(
        str(p.relative_to(root_dirpath)) for p in (root_dirpath / "src").glob("*.c"))
    trees = {f: ast(f, panos) for f in filepaths}
    definitions = definitions_in(trees.values())
    total = 0
    for filepath in filepaths:
        edits, missed = find(filepath, trees[filepath], definitions)
        # One edit per place: a node may be wanted twice (both sides, or a
        # comparison inside an argument)
        edits = sorted(set(edits))
        for start, end, before, after, kind, line in edits:
            if before != ")":
                print(f"{filepath}:{line}: {kind}")
        for kind, line, name in missed:
            print(f"{filepath}:{line}: {kind} {name} in a macro or header: edit it by hand")
        total += len(edits) + len(missed)
        if edits and not dry:
            apply(filepath, edits)
    print(f"{total} found", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])

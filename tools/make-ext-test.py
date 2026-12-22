#!/usr/bin/env python3
"""Make tests/ext.z5: a version 5 story, assembled here, that tries extended
opcodes ITF had not, or had otherwise: the auxiliary forms of save and
restore (Standard 1.0, 7.6), print_unicode and check_unicode (3.8.5), and
set_font (8.1.3).

It saves the four bytes "WXYZ" to a file named "TEST.AUX" (CambZ's
"test-txt"), restores them into a table that held "...." and prints what
each call stored and the table; then restores from "NONE.AUX", which is
not there, and prints what that stored, 0. Then it prints what
check_unicode stores for "A" (3, printed and typed) and for e acute (0), and
prints both with print_unicode: "A?". Last, what set_font stores asked for
fonts 3 (0: CambZ has not character graphics), 0 (1, the font, unchanged),
4 (1) and 1 (4). Run it with tools/check-host.sh and
tools/check-panos.sh, which compare its output with tests/ext.out.

    tools/make-aux-test.py [OUTPUT]
"""

import struct
import sys
from pathlib import Path

CODE = 0x400            # high memory, static memory, and the first instruction
LENGTH = 0x600

TABLE_SAVED = 0x100     # "WXYZ"
NAME_SAVED = 0x110      # the file's name, a length byte then its characters
TABLE_RESTORED = 0x120  # "....", restored into
NAME_MISSING = 0x130
DICTIONARY = 0x200
ABBREVIATIONS = 0x280
OBJECTS = 0x2C0
GLOBALS = 0x300         # global 0 is variable 0x10

SAVE, RESTORE = 0x00, 0x01      # extended opcodes
PRINT_UNICODE, CHECK_UNICODE = 0x0B, 0x0C
SET_FONT = 0x04
STACK = 0x00


def ext(opcode, table, length, name, store):
    """save or restore: large table, small length, large name; store."""
    return bytes([0xBE, opcode, 0b00_01_00_11]) + struct.pack(
        ">HBHB", table, length, name, store)


def check_unicode(ch, store):
    """check_unicode: one large constant; store."""
    return bytes([0xBE, CHECK_UNICODE, 0b00_11_11_11]) + struct.pack(">HB", ch, store)


def print_unicode(ch):
    return bytes([0xBE, PRINT_UNICODE, 0b00_11_11_11]) + struct.pack(">H", ch)


def set_font(font, store):
    """set_font: one small constant; store."""
    return bytes([0xBE, SET_FONT, 0b01_11_11_11, font, store])


def print_num(variable):
    return bytes([0xE6, 0b10_11_11_11, variable])


def print_table(table, count):
    """loadb table i -> sp; print_char sp; for each byte."""
    code = b""
    for i in range(count):
        code += bytes([0xD0, 0b00_01_11_11]) + struct.pack(">HBB", table, i, STACK)
        code += bytes([0xE5, 0b10_11_11_11, STACK])
    return code


NEW_LINE = bytes([0xBB])
QUIT = bytes([0xBA])


def counted(text):
    return bytes([len(text)]) + text.encode("ascii")


def story():
    memory = bytearray(LENGTH)
    memory[0] = 5
    struct.pack_into(">H", memory, 0x04, CODE)              # high memory
    struct.pack_into(">H", memory, 0x06, CODE)              # first instruction
    struct.pack_into(">H", memory, 0x08, DICTIONARY)
    struct.pack_into(">H", memory, 0x0A, OBJECTS)
    struct.pack_into(">H", memory, 0x0C, GLOBALS)
    struct.pack_into(">H", memory, 0x0E, CODE)              # static memory
    memory[0x12:0x18] = b"261222"                           # serial number
    struct.pack_into(">H", memory, 0x18, ABBREVIATIONS)
    struct.pack_into(">H", memory, 0x1A, LENGTH // 4)       # length; checksum 0

    memory[TABLE_SAVED:TABLE_SAVED + 4] = b"WXYZ"
    name = counted("TEST.AUX")
    memory[NAME_SAVED:NAME_SAVED + len(name)] = name
    memory[TABLE_RESTORED:TABLE_RESTORED + 4] = b"...."
    name = counted("NONE.AUX")
    memory[NAME_MISSING:NAME_MISSING + len(name)] = name
    memory[DICTIONARY:DICTIONARY + 4] = bytes([0, 9, 0, 0])  # no separators, no words

    code = (
        ext(SAVE, TABLE_SAVED, 4, NAME_SAVED, 0x10)
        + print_num(0x10) + NEW_LINE
        + ext(RESTORE, TABLE_RESTORED, 4, NAME_SAVED, 0x11)
        + print_num(0x11) + NEW_LINE
        + print_table(TABLE_RESTORED, 4) + NEW_LINE
        + ext(RESTORE, TABLE_RESTORED, 4, NAME_MISSING, 0x12)
        + print_num(0x12) + NEW_LINE
        + check_unicode(ord("A"), 0x13) + print_num(0x13) + NEW_LINE
        + check_unicode(0xE9, 0x14) + print_num(0x14) + NEW_LINE
        + print_unicode(ord("A")) + print_unicode(0xE9) + NEW_LINE
        + set_font(3, 0x15) + print_num(0x15) + NEW_LINE
        + set_font(0, 0x16) + print_num(0x16) + NEW_LINE
        + set_font(4, 0x17) + print_num(0x17) + NEW_LINE
        + set_font(1, 0x18) + print_num(0x18) + NEW_LINE
        + QUIT
    )
    memory[CODE:CODE + len(code)] = code
    return bytes(memory)


def main():
    output_filepath = Path(sys.argv[1] if len(sys.argv) > 1
                           else Path(__file__).resolve().parent.parent / "tests" / "ext.z5")
    output_filepath.write_bytes(story())
    print(f"made {output_filepath}")


if __name__ == "__main__":
    main()

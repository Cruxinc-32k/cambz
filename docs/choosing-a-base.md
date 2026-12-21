# Choosing the interpreter to port

CambZ is ported from the InfoTaskForce interpreter, version 4.02 beta (1992). This
note records why, and what was measured. It was written on 20 December 2026.

## The candidates

All are C source in the IF Archive, `if-archive/infocom/interpreters/old/` and
`.../zip/`.

| Interpreter | Date | Z-machine versions | C | Source | Licence |
|---|---|---|---|---|---|
| ITF 1.0 | 1987 | 3 | K&R | 63 KB, 16 files | none stated |
| zmachine 2.24 | 1990 | 3 | K&R | 62 KB | none stated |
| ITF 4.01pl2 | 1992 | 1-5 | K&R | 232 KB | none stated |
| **ITF 4.02 beta** | 1992 | 1-5 | K&R | 274 KB | none stated |
| pinfocom 3.0 | 1992 | 3 | K&R by macros | 190 KB without the Amiga files | GPL 2 |
| ZIP 2.0 | 1993 | 1-5 | ANSI | 319 KB | none stated |
| Zterp 0.3 alpha | 1994 | 3-5 | ANSI | 51 KB | |

Acorn's compiler takes only K&R C (see `c/compiler-faults.md` in the
acorn-32016-notes repository), which favours the first five. Of those only ITF 4.x
plays versions 4 and 5.

## How they were tested

On the host, with flags that mimic the Acorn compiler where they can:

```
clang -std=gnu89 -funsigned-char -w -Wno-return-type -Wno-implicit-function-declaration \
      -Wno-int-conversion -g -O1 -fsanitize=address,undefined -DRCFILE='"infocom.rc"' *.c
```

No platform macro was defined, so ITF 4.x used its generic stdio defaults from
`machine.h`. The stories are those of `tools/fetch-stories.sh`.

## Results

**Version 3 games** (`advent.z3`, compiled by ZILF; `catseye.z3`, `dejavu.z3`, by
Inform): ITF 1.0 played all three, with save and restore. ITF 4.01pl2 and 4.02 played
the Inform games, with save and restore, but at Adventure's opening "Do you need
instructions? (y/n)" they reject every answer.

The cause is in `read_line` in `input.c`, in both 4.01 and 4.02: for every version
it stores the length of the typed line in byte 1 of the text buffer and the text
from byte 2. That is the layout of versions 5 and later. In versions 1 to 4 the
text starts at byte 1 and ends with a zero. Infocom's games read only the parse
buffer, so the mistake did not show; ZILF's yes/no routine reads the text buffer.

**CZECH 0.8**, version 5 (`czech.z5`), against `czech.out5`: 4.01pl2 and 4.02 both
pass tests 1 to 272 (jumps, variables, arithmetic, logic, memory, subroutines,
objects), and both stop at test 273, Standard 1.0's properties of length 64, with
"Internal Error #24".

**Praxix**, version 5 (`praxix.z5`):

| Test | 4.01pl2 | 4.02 beta |
|---|---|---|
| operand, arith, comarith, bitwise, shift, inc, incchk, array, indirect, throwcatch | pass | pass |
| undo | `@save_undo failed` | 1 failure |
| multiundo | `First @save_undo failed` | `First @restore_undo failed` |
| streamtrip (output stream 3) | 3 failures | 3 failures |
| streamop | 1 failure | 1 failure |
| tables (`copy_table`) | 1 failure | 1 failure |
| specfixes | `get_prop_len 0` reads outside memory | the same |

## Why 4.02 beta

- It plays versions 1 to 5, and its core passes everything the tests check before
  the Standard's later additions.
- It is K&R C throughout, and `machine.h` collects every platform service (cursor,
  erasing, windows, keyboard, clock) into macros with stdio defaults. A Panos port
  is a new section there and an I/O module, as `scrn.c` was for chess.
- Built with only the generic code, its largest module preprocesses to about 28 KB,
  below the compiler's limit of about 47 KB.
- Against 4.01pl2 it is never worse, and it adds: casts that truncate values
  explicitly to bytes when storing, `read` that ends on function keys and returns
  the terminating key in version 5, a partial `save_undo`, a print buffer that
  wraps correctly, and the debugging options without `CHEAT`.

Its one problem on the host: under `__STDC__`, `dclproto` in `infocom.h` declares
prototypes, and with the generic `Void` (defined as `int`) a function declared
`( Void )` takes one argument. Acorn's compiler does not define `__STDC__`, so it
does not arise there. The host build must make `dclproto` declare `func ()`.

## What is known to need doing

- The version 1 to 4 text-buffer layout in `read_line` and the parse positions.
- `get_prop_len 0` must return 0 (Standard 1.0, and Praxix's specfixes).
- Output stream 3, `copy_table`, undo, and Standard 1.0 properties.
- The single-key, timed and split-window input of versions 4 and 5. Panos's
  `getchar()` returns whole, echoed lines. Two routes are documented but untried:
  the device `rawkb:` (Panos Guide to Operations, table 2-2: unechoed and
  untranslated) and `OSByte` called from C (Panos Technical Reference; OSBYTE 129
  reads a key with a timeout, OSBYTE 128 with X=255 counts the keyboard buffer).
  `OSByte(&r1,&r2,&cbit,135,0,0)` was measured working in the chess project's
  `probes/probe4.c`.

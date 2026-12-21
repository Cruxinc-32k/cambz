# Porting ITF 4.02 beta to Panos

What CambZ changes in the InfoTaskForce interpreter, and why. The original is
`original/itf-4.02beta/`; `src/` began as an unchanged copy of it (commit
"Copy the source of ITF 4.02 beta into src/, unchanged"), so `git diff` against
that commit shows every change. Changes in the source are marked `CambZ:`.

## Only two platforms

CambZ builds for Panos and, for testing, for the host. The code for the original's
other platforms (Unix terminals, MS-DOS, Amiga, Macintosh) was removed, which
took the source from 316 KB to 200 KB, small enough for a double-sided DFS floppy
and easier to read. It was removed mechanically, by:

```sh
unifdef -UUNIX -USYS_V -UBSD -UTURBOC -UMSC -UMSDOS -UAMIGAOS -UTHINKC -ULSC \
    -UANSI_ESCAPE -UANSI_COLOR -UCURSES -UCURSES_COLOR -UTERMINFO -UTERMCAP \
    -UWANT_COLOR -U__TURBOC__ FILE
```

`original/itf-4.02beta/` keeps it all.

## File names

A DFS floppy allows seven characters in a name, so four modules were renamed:
`enhanced.c` is `enhance.c`, `plus_fns.c` is `plusfns.c`, `property.c` is
`prop.c` and `variable.c` is `vars.c`. `infocom.c`, which has `main`, is `cambz.c`:
Panos's linker names the program after the first module, so it is `cambz-rif`.

`file.c` is `czfile.c` and `io.c` is `czio.c`. The Panos library has modules
named `File` and `IO`, and the linker took ours for them and left out theirs:
"no definition found for code symbol FindInput" and the like.

## Names

Acorn's linker ignores case, and the Panos library defines `Stop`, `Name`,
`FileName`, `Allocate`, `Deallocate` and `Call`, which clash with the variables
`stop` and `name` and the functions `filename`, `allocate`, `deallocate` and
`call` ("makes unqualified reference to symbol Stop which is multiply defined").
`infocom.h` renames them with `#define`, to `cz_stop` and so on.

## For the host build

- **`dclproto` never declares prototypes** (`infocom.h`). Under `__STDC__` it
  declared them, and with the generic `Void` of `machine.h`, which is `int`, a
  prototype `( Void )` takes one argument. Acorn's compiler has no prototypes, so
  without them the host builds the same program.
- **A default `RCFILE`** (`machine.h`): the generic configuration had none.

## For Acorn's compiler

- **No casts in array sizes** (`infocom.h` and the arrays). Acorn's cc 1.6 never
  finishes compiling an array whose size has a cast in it: `a[((unsigned char)8)+1]`
  runs until stopped, while `a[8+1]` compiles in seconds. ITF's constants are
  casts, such as `MAX_PARAMS`, `((byte)0x08)`. Each one used for a size now has a
  plain twin, such as `MAX_PARAMS_N`, which the arrays use; elsewhere the cast
  constant is unchanged. Found with `tools/try-cc.sh` and the files it compiled.
  Beebium's developers traced it in the debugger to a fault of the compiler's
  first pass: it follows a null pointer in the expression tree and recurses
  without end, and a real machine does the same.
- **No casts in case labels** (`infocom.h`). The same fault: `case ((unsigned
  char)1):` never finishes compiling. `VERSION_1` to `VERSION_5`, `BELL`,
  `VERTICAL_TAB` and the `SH_` codes, the constants used as case labels, are
  plain numbers.
- **`TRUE` is `1`**, not `(!FALSE)` (`infocom.h`). A static variable initialised
  with a constant expression using `!` or `==`, followed by another initialised
  variable, makes the compiler's second pass fail: `int a = (!0) ; int b = 80 ;`
  gives "LLBE fails -- program failure in module pass2/Adump/3, please submit a
  CSR", and `char a = (1==1) ; int b = 80 ;` the same with "Adump/2". `globals.c`
  failed so, with "pass2/Stack".
- **No value of `n++` or `n--` on an unsigned short.** Where the value is used,
  as in `c = n--`, `while ( n-- )`, `if ( n-- )` or `a[i]++` as an operand, the
  second pass fails: "LLBE fails -- program failure in module pass2/Amap". The
  same on a `short`, an `unsigned char` or through a pointer (`*p++`) is right,
  and so are `--n` and `n--` as a statement of its own. The nine loops `while
  ( n-- )` are `while ( n != 0 ) { --n ; ... }`; none uses `n` after the loop.
- **No constant `/` or `%` with an unsigned side.** `((unsigned short)6)/3`,
  `((unsigned)6)%3` and `6/((unsigned short)3)` fail in the second pass with
  "pass2/C-op"; `*`, `-`, shifts and the same division at run time are right.
  `STD_ENCODED_SIZE` and `PLUS_ENCODED_SIZE` are the casts of their plain twins.
- **No call straight through an array of function pointers.** `(*t[i])()` fails
  in the second pass ("pass2/Not in use", "pass2/Register not claimed") or with
  "Heap failure -- Cannot extend heap", even `(*t[1])()`. Through a variable it
  is right, so the nine calls through the opcode tables `jmp_op0` to `jmp_op2`
  are `{ proc_ptr op = jmp_op1[n] ; (*op)( x ) ; }`. A call through a global
  pointer, such as `PrintChar`, or a structure member is right.
- **A module with no function cannot refer to others.** `globals.c` has only
  data, among it the opcode tables of pointers to other modules' functions,
  and the linker refused it: "Fatal error: unused link table entries in module
  globals". One function, `cz_globals`, cures it.
- After one of these failures, later compiles on the same machine may give
  "internal error", "Heap failure -- Cannot extend heap" or hang, so test each
  suspect on a fresh machine (`tools/probe-cc.sh`).

`tools/audit-acorn-c.py` finds the last three faults in the source, and the
unsigned shorts and right shifts that cc 1.6 compiles differently.

## Batch mode, for testing

- **`-b`**: a fixed random seed (`seed_random` in `czio.c`), no `[MORE]`, and input
  echoed. Transcripts then depend only on the story and the commands.
- **`-i FILE`**: read the commands from a file instead of the keyboard. Panos's
  own `-input` redirection is for its utilities, and a C program cannot rely on it.
- Options may be in several arguments (`main` in `infocom.c`).
- All keyboard input goes through `cz_input_char` (`czio.c`), which reads the file
  in batch mode, `GET_CH` for a single key, or `getchar`.
- The single-key read of versions 4 and 5 (`plus_fns.c`) ends the game at the end
  of the input, as the line read did, instead of looping for ever.

## Bugs fixed

- **The text buffer of versions 1 to 4** (`read_line`, `std_parse_buffer` and
  `plus_parse_buffer` in `input.c`). ITF stored a count in byte 1 and the text
  from byte 2 for every version, which is the layout of version 5. In versions 1
  to 4 the text starts at byte 1 and ends with a zero, and may be one character
  shorter than byte 0 says (Standard 1.1, section 15). Infocom's games read only
  the parse buffer, so it did not show; ZILF's Adventure reads the text for its
  yes-or-no question, and rejected every answer. The positions of words in the
  parse buffer, which games use to quote a word they do not know, were one too
  high for the same reason.

## Tests

`tools/check-host.sh` builds the host program and plays `tests/NAME.cmds`
against each story, comparing the transcript with `tests/NAME.out`. The stories
come from `tools/fetch-stories.sh`. The expected transcripts record the
interpreter as it is, bugs included; a fix changes them, in the same commit.

Known faults still recorded there: CZECH stops at test 273 (Standard 1.0's
properties of length 64); Praxix fails `undo`, `multiundo`, `streamtrip`,
`streamop` and `tables`, and its `specfixes` test (not run) reads outside memory
in `get_prop_len 0`.

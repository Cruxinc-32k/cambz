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
- **The preprocessor expands `#define` lines that `#ifndef` skips.** With
  `GET_CH` defined as `panos_get_ch`, the skipped default `#define GET_CH
  getchar` became `#define panos_get_ch getchar`, and the bare `getchar`, a
  macro with arguments in `stdio.h`, stopped the compile: "number of macro
  actual parameters does not agree with definition". The default is now a
  function, `default_get_ch`. A skipped `#define` must not name a macro with
  arguments without them.
- **A variable may not have the name of a type.** `unsigned char header[4] ;`,
  inside a function, where ITF's `header` is a `typedef`, gives "declaration
  syntax fault", and the variable's uses then fail as well. Standard C lets a
  variable in a block hide a type, so clang does not object.
- After one of these failures, or a hang stopped with Escape, later compiles
  on the same machine may give "internal error", "Heap failure -- Cannot
  extend heap" or hang, though the same file compiles on a fresh machine. The
  cause is not known: Panos may not take back the memory of a program that
  failed, or the compiler may leave something behind. Test each suspect on a
  fresh machine (`tools/probe-cc.sh`). A test to tell them apart, not yet run:
  make one compile fail, then look for files left on the disc, run a large
  program other than the compiler, and compile a file known to be good. If the
  other program runs out of heap too, it is Panos; if only the compiler goes
  wrong, it is the compiler.

`tools/audit-acorn-c.py` finds the n++, division and function-pointer faults
in the source, and the unsigned shorts and right shifts that cc 1.6 compiles
differently.

## Unsigned shorts, which the compiler gets wrong without a word

The faults above stop the compiler. These three compile, and the program then
does the wrong thing; the interpreter's `word` is an `unsigned short`, so they
were everywhere. Beebium's developers confirmed the rules from the generated
code.

- **Where a condition, an argument, a `switch` or a `return` reads an unsigned
  short, it is taken as signed.** For `g` = 0xFFFF, `if ( g == 0xFFFF )` is
  false, `if ( g > 0x7FFF )` false and `if ( g < m )` true for `m` = 1; the same
  in a `while`, a `for` or an `&&` inside them. As a value, `x = ( g == 0xFFFF
  )` or in `?:`, it is right. Equality between two unsigned shorts is right,
  and so is equality with a constant under 0x8000. Any operand that is already
  an `int` expression is right: `(int)g`.
- **A cast of an unsigned short to `short` does nothing**: `(int)(signed_word)g`
  is 65535, `(signed_word)g / 2` is 32767 and `if ( (signed_word)g < 0 )` is never
  true. Only storing it into a `short` variable makes it negative.
- **No narrowing cast does anything.** `(byte)g` is 256 for `g` = 256,
  `(byte)r + 1` is 0x1235 for `r` = 0x1234, and `(word)i` is 0x11234 for `i`
  = 0x11234, as a value as well as in a condition. Only storing into a `byte`
  or `word` variable cuts the value down.

The first broke the page table, whose end is marked 0xFFFF: the program stopped
at once with "Internal Error #21". The second would have broken all the
Z-machine's signed arithmetic, and the third its 16-bit arithmetic, which the
original does with `(word)( ... )`. `tools/fix-acorn-c.py` rewrote the source:

- `(int)( )` round each unsigned short compared (where it matters), passed to
  a parameter that is not a `word`, switched on, or returned as an `int`;
- `SIGNED_WORD(x)`, a sign extension by hand defined in `infocom.h`, for each
  `(signed_word)x`;
- a mask in each narrowing cast of something wider: `(word)(e & 0xFFFF)`,
  `(byte)(e & 0xFF)`.

Run it again after changing the source. It should list only four casts in
macros, each harmless: two in `options.c` and one in `prop.c` whose values fit,
and `(word)TIME_FUNCTION` in `czio.c`, stored straight into a `word`.

`printf` has its own quirk: `%lX` prints the number in decimal followed by an
X. `%lx` is right, and it and `%x` print capitals, so the `-d` trace uses `%lx`.

`>>` on a negative `int` is a logical shift: `-8 >> 1` is 2147483644. C allows
that, so it is no fault, but code that expects the sign to be shifted in goes
wrong. ITF never shifts a negative number: `arithmetic_shift` (`plusfns.c`)
shifts the complement of a negative value and complements the result, and the
other shifts that `tools/audit-acorn-c.py` lists are of values that cannot be
negative.

## Acorn's C library and the Tube

The 32016 has no disc and no screen of its own. Every file operation and every
character on the screen is a call to the BBC Micro's MOS, sent across the Tube
and carried out by its 2 MHz 6502: Panos turns each of its own operations into
MOS calls (OSFILE, OSGBPB, OSBGET, OSWRCH and so on), and the Tube carries
them one at a time. How much a program asks of the 6502, and in how many calls,
decides its speed far more than anything it does on the 32016. Acorn C's
standard library does not take that into account, and Panos's own library
does. Measured at a real machine's speed, in Beebium:

- **`fread` and `getc` read a DFS file at about 0.9 ms a byte**, 1.1 KB a
  second: 12.3 s for CambZ's 13.6 KB title. It made no difference whether
  `fread` was asked for one item of 13,631 bytes, 13,631 items of one byte, or
  1 KB at a time: the library seems to fetch each byte from the host on its own
  (one OSBGET each, a guess not yet traced). Panos's `LoadFile` (Panos
  Programmer's Reference Manual 7.9) loads the whole file with one OSFILE on the
  host, as Panos's `copy` does: 2.7 s for the same file, about 5 KB a second,
  the speed of the floppy itself. From C:

  ```c
  extern int LoadFile () asm ;
  result = LoadFile ( name,strlen ( name ),size,buffer ) ;   /* < 0: an error */
  ```

  A Panos STRING is passed as its characters and their number. For a stream,
  `BlockRead` and `SBlockRead` (manual 6.17 and 6.22) read a block with one
  call; not yet tried.
- **Output to the screen is one OSWRCH a byte**, however it is written:
  `putc`, `fwrite` of a large block, or Panos's own stream calls. The 6502
  spends about 0.1 ms on each byte of VDU codes, more on one that prints a
  character in MODE 0 (Beebium's developers' measurement). Nothing on the 32016
  can make that faster, but the 32016 can keep the 6502 from waiting: the host
  sits idle while the 32016 works out the next bytes, so work them all out
  first and send them in one go. CambZ's title took 17.5 s to draw while it was
  expanded and sent a byte at a time, `fwrite` in 1 KB blocks being no faster,
  and 4.8 s when it was expanded in memory first and sent with one `fwrite`.
- **`printf` and the rest of stdio** go the same way to the screen; text output
  of a game is a few hundred bytes at a time, where none of this shows.

So: read files whole with `LoadFile`, or in blocks through Panos's stream
calls, not with stdio; and prepare output before sending it. ITF reads the
story with `fread` in blocks of 512 bytes (`czfile.c`); Adventure's 66 KB
take about 18 s to load, which `LoadFile` could make about 13.

## Batch mode, for testing

- **`-b`**: a fixed random seed (`seed_random` in `czio.c`), no `[MORE]`, and input
  echoed. Transcripts then depend only on the story and the commands.
- **`-i FILE`**: read the commands from a file instead of the keyboard. Panos's
  own `-input` redirection is for its utilities, and a C program cannot rely on it.
- Options may be in several arguments (`main` in `infocom.c`).
- All keyboard input goes through `cz_input_char` (`czio.c`), which reads the file
  in batch mode, `GET_CH` for a single key, or `getchar`.
- The single-key read of versions 4 and 5 (`plusfns.c`) ends the game at the end
  of the input, as the line read did, instead of looping for ever.

## The screen and keyboard on Panos

The Panos routines are at the end of `czio.c`, under `#ifndef HOST`, and
`machine.h` names them. In batch mode each one is the default routine, so the
transcripts stay the host's.

- **The screen** is MODE 3, 80 columns by 25 lines, written through the device
  `rawvdu:`, which passes VDU codes on (standard output shows them as `[16]`).
  The interpreter uses 79 columns: a character in the last column of a text
  window's last line makes the VDU drivers scroll it at once.
- **The windows** are VDU text windows (VDU 28), so the VDU drivers scroll the
  lower window by themselves. In versions 1 to 3 the status line, in inverse
  (VDU 17), is the screen's first line, outside the lower window. A line or a
  window is erased by making it a text window and clearing that (VDU 12). Where
  the cursor is comes from the VDU drivers (OSBYTE 134), so text that Panos
  echoes is counted too.
- **A line typed in versions 1 to 3** is read by Panos (`getchar`), with its
  echo and editing, COPY included. **Versions 4 and 5** read single keys
  (OSBYTE 129) and echo them: the cursor keys give the Z-machine's 129 to 132
  and f1 to f9 its 133 to 141 (OSBYTE 4 and 225, only while CambZ runs), and
  DELETE rubs out. In a line, keys outside ASCII and control characters are
  ignored; ITF ended the line at a cursor key.
- **ESCAPE** is an ordinary key, 27, while CambZ runs (OSBYTE 229). Panos would
  otherwise end the program at once, with "Fatal event: Escape", leaving the
  text window and the keys as CambZ set them. A game is left with its own
  `quit`. Panos can also send the Escape event to a handler of the program's
  (`DeclareEventHandler`, Panos Programmer's Reference Manual, chapter 12),
  should ESCAPE ever need to stop CambZ.
- **The time** is Panos's `BinaryTime`, in centiseconds; a timed read counts
  in tenths of a second (`ONE_SECOND`).
- Output is sent before each wait for a key (`FLUSH_IO`).
- **The title screen** is `title-dat`, beside the program: a picture in MODE
  0, shown while the story loads and replaced by MODE 3 when the game first
  uses the screen. `tools/make-title.py` makes it on the host from
  `docs/images/`. It holds the VDU codes that draw the picture, compressed: each
  8 by 8 cell is character 128 defined (VDU 23) and printed, hidden by the
  palette until the end (VDU 19). The program loads the file with Panos's
  `LoadFile`, expands it (LZSS) in memory, and sends the codes to `rawvdu:` in
  one write (`panos_title` in `czio.c`), so it knows nothing of the picture, and
  it reads the file through Panos, from any filing system. The picture, of a
  punt below King's College, is 27 KB of codes and 16.0 KB on the disc.

  At a real machine's speed the earlier picture (24 KB of codes in 13.6 KB) took
  8.8 s: 2.7 s to load, 1.3 s to expand and 4.8 s to draw. The punt appears 0.8
  s later than it did, 32 s after the command, and the game starts at 50 s,
  the program taking 22 s to load and Adventure's story 18 s. The first version, which read
  the file with `getc` and sent each byte as it was expanded, took 17.5 s to
  draw; why is in "Acorn's C library and the Tube", above.

  Time it on a machine the console did not start (the server's `start`, with
  `BEEBIUM_TARGET` for `tools/press.py` and `tools/snap.py`): with `console run`
  the console's serial copy of the output holds each byte to 19200 baud, and the
  first version took 34 s. Plotting the picture as lines would take 9,332 runs of
  white, and a cache of all 128 characters would save only 92 of 2,120
  definitions. Loading the picture into the host's screen memory with a host
  `*LOAD` (Panos's `Star` utility) works from the hard disc, but it goes round
  Panos, and from a floppy it cannot work: the host's filing system is
  whichever Panos used last (see below).
- **A story's own picture.** CambZ first looks for a picture beside the
  story, with the story's name and the type `-pic`: `adfs::0.$.games.advent-dat`
  has `adfs::0.$.games.advent-pic`. Without one it uses `title-dat` beside the
  program. `tools/make-title.py --out` makes them from
  `docs/images/stories/STORY.png`. A type is a directory: on ADFS and NFS
  `File$-` maps any type `-xyz` to `_xyz`, so `-pic` needs nothing there, but
  on DFS each type needs a letter of its own, and Panos has none for `-pic`
  (`set var file$dfs:-pic "k.-"` would give it `k`, one of the letters the
  Guide to Operations, Table 2-5, leaves to users).
- **A disc for each game.** `tools/make-discs.sh games` makes a single-sided
  disc for each game: the program, the story, the game's picture as the disc's
  `title-dat` (no new type), and `install`, a command file that copies the
  game to a hard disc or file server (`install`, or `install -dir nfs::$.games`)
  with the picture beside the story as `STORY-pic`, so that games can share a
  directory, and `readme-txt`, which says how to play, install and save, and
  which `install` copies as `STORY-txt`. Panos has no `type` command: `copy
  readme-txt`, with no destination, prints it, so the readme is kept to 21
  lines, to fit on the screen with the command. Adventure fills its disc (791
  of 798 sectors): a saved game, 53 sectors, does not fit, and `SaveFile` fails.
- **Files from a command file.** Run from a command file, Panos's `fopen` of
  a file fails, and Panos may then panic ("Store.SystemDeallocate fails") as it
  tidies up after the failed open, freeing a field of its own it never set
  (traced by Beebium's developers with the coprocessor debugger). So on Panos
  CambZ reads the story whole with `GetFileInformation` and `LoadFile`
  (`czfile.c`), and saves and restores a game in memory with `SaveFile` and
  `LoadFile`: no file is ever open. It is faster too. The saved file is the
  same as ITF's on any machine. `SaveFile ( name,strlen ( name ),length,buffer )`
  (Programmer's Reference Manual 7.10) replaces a file of the same name.
- **A command file with the story's name.** After a game run from a command
  file named like its story (`e.dejavu` playing `d.dejavu`), every later
  command file fails with "Channel" from the host's DFS; with another name
  (`e.g1`) all is well. So the game discs have
  no command file to play the game: type `cambz advent-dat`.
- **Keys in a command file.** A program run from a command file has the
  command file as its standard input. A version 3 game read its commands
  with `getchar`, so it met the end of the file and stopped. CambZ now reads
  and echoes keys itself whenever it has the screen (`own_keys`), in every
  version, as it did for versions 4 and 5.
- **Names of saved games** may now hold the characters of Panos's names
  (`-`, `$`, `&`, `@`, `_`), as in `adfs::0.$.games.advent1-dat`; ITF took
  only letters, digits, `/`, `:` and `.`.
- **How Panos reaches a filing system**, traced by Beebium's developers:
  every operation is an ordinary MOS call from the 32016, run by the Tube host
  code at &0400. Panos selects the host's filing system with OSBYTE 143
  (service call 18: 4 for DFS, 8 for ADFS) only when an operation names another
  one, and does not switch back. It sets the DFS directory with `*DIR`, reads a
  DFS catalogue raw (OSWORD &7F), and loads a whole file with one OSFILE. So a
  host command such as `Star LOAD` runs under whichever filing system loading
  `Star` itself selected, and `Star DISC` leaves Panos unable to find its own
  commands on the hard disc.

## Bugs fixed

- **`scan_table` compares the whole value with each byte** (`adv_compare2` in
  `plusfns.c`). It compared only the low byte, so 256 matched a zero byte
  (Praxix's `tables`). Panos's compiler, dropping the `(byte)` cast, gave the
  right answer first, which showed the bug.
- **A timed read of a key** (`get_key` in `plusfns.c`). ITF divided the time,
  in tenths of a second, by 10, so a time under a second became 0, which
  `wait_for_key` took for 65536 seconds; and a time of 0, no limit, likewise.
  The time is now passed on in tenths, and 0 is a read without a limit.
- **DELETE at the start of a line** (`read_char` in `czio.c`, `read_line` in
  `input.c`). In versions 4 and 5 every backspace was echoed, so one with
  nothing to rub out rubbed out the prompt. `read_line` echoes it now, when it
  takes a character out.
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
properties of length 64); Praxix fails `undo`, `multiundo`, `streamtrip`
and `streamop`, and its `specfixes` test (not run) reads outside memory
in `get_prop_len 0`.

`tools/check-panos.sh` plays the same tests on an emulated machine, with the
program `tools/build-panos.sh` built, and compares each transcript with the
host's: they should be the same, byte for byte.

The test disc holds no empty file (`czech.cmds` is a blank line). oaknut puts an
empty file at the start sector of the next file but lists it above that file
in the catalogue, and Acorn DFS, looking for room for a new file, then sees a
gap that is not there: the game `dejavu` saved overwrote the commands of the
next test.

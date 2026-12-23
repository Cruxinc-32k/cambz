# Porting ITF 4.02 beta to Panos

What CambZ changes in the InfoTaskForce interpreter, and why. The original is
`original/itf-4.02beta/`; `src/` began as an unchanged copy of it (commit
"Copy the source of ITF 4.02 beta into src/, unchanged"), so `git diff` against
that commit shows every change. Changes in the source are marked `CambZ:`.

What CambZ learned about Panos, Acorn's C compiler and the Tube in general is in
[acorn-32016-notes](https://github.com/rob-smallshire/acorn-32016-notes), shared
with the port of Cambridge Chess (a clone is at `~/Code/acorn-32016-notes`). This
file keeps only what is CambZ's own, and links to the notes for the rest.

[faults]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/c/compiler-faults.md
[linking]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/c/compiling-and-linking.md
[language]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/c/language-and-library.md
[calling]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/panos/calling-panos-from-c.md
[commands]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/panos/commands.md
[files]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/panos/files.md
[keyboard]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/panos/keyboard.md
[screen]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/panos/screen.md
[speed]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/panos/speed.md
[discs]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/guides/discs-and-archives.md
[driving]: https://github.com/rob-smallshire/acorn-32016-notes/blob/master/guides/driving-panos-with-beebium.md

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
`file.c` is `czfile.c` and `io.c` is `czio.c`, because the Panos library has
modules named `File` and `IO` ([Compiling and linking][linking]).

## Names

Acorn's linker ignores case, and the Panos library defines `Stop`, `Name`,
`FileName`, `Allocate`, `Deallocate` and `Call` ([Compiling and
linking][linking]). `infocom.h` renames ITF's `stop`, `name`, `filename`,
`allocate`, `deallocate` and `call` with `#define`, to `cz_stop` and so on.

## For the host build

- **`dclproto` never declares prototypes** (`infocom.h`). Under `__STDC__` it
  declared them, and with the generic `Void` of `machine.h`, which is `int`, a
  prototype `( Void )` takes one argument. Acorn's compiler has no prototypes, so
  without them the host builds the same program.
- **A default `RCFILE`** (`machine.h`): the generic configuration had none.

## For Acorn's compiler

Each of these works round a fault of cc 1.6 described in [Faults in Acorn's C
compiler][faults], where CambZ found most of them.

- **No casts in array sizes or case labels** (`infocom.h`). ITF's constants are
  casts, such as `MAX_PARAMS`, `((byte)0x08)`. Each one used for a size has a
  plain twin, such as `MAX_PARAMS_N`, which the arrays use; elsewhere the cast
  constant is unchanged. `VERSION_1` to `VERSION_5`, `BELL`, `VERTICAL_TAB`
  and the `SH_` codes, used as case labels, are plain numbers.
- **`TRUE` is `1`**, not `(!FALSE)` (`infocom.h`), for `globals.c`'s
  initialisers.
- **No value of `n--` on an unsigned short.** The nine loops `while ( n-- )`
  are `while ( n != 0 ) { --n ; ... }`; none uses `n` after the loop.
- **No constant `/` or `%` with an unsigned side.** `STD_ENCODED_SIZE` and
  `PLUS_ENCODED_SIZE` are the casts of their plain twins.
- **No call straight through an array of function pointers.** The nine calls
  through the opcode tables `jmp_op0` to `jmp_op2` are
  `{ proc_ptr op = jmp_op1[n] ; (*op)( x ) ; }`.
- **`globals.c` has a function**, `cz_globals`, since the linker refuses a module
  of data only that refers to others ([Compiling and linking][linking]).
- **`GET_CH`'s default is a function**, `default_get_ch`, not `getchar`, which
  the preprocessor expanded inside a skipped `#ifndef`.
- **No variable has the name of a type**: a local `header` is `lengths`.
- After one compile fails, others on the same machine may fail too; test each
  suspect on a fresh machine with `tools/probe-cc.sh`.

`tools/audit-acorn-c.py` finds the n++, division and function-pointer faults
in the source, and the unsigned shorts and right shifts that cc 1.6 compiles
differently.

## Unsigned shorts, which the compiler gets wrong without a word

The interpreter's `word` is an `unsigned short`, so cc 1.6's three silent faults
with them ([Faults in Acorn's C compiler][faults]) were everywhere. The first
broke the page table, whose end is marked 0xFFFF: the program stopped at once
with "Internal Error #21". The second would have broken all the Z-machine's
signed arithmetic, and the third its 16-bit arithmetic, which the original does
with `(word)( ... )`. `tools/fix-acorn-c.py` rewrote the source:

- `(int)( )` round each unsigned short compared (where it matters), passed to
  a parameter that is not a `word`, switched on, or returned as an `int`;
- `SIGNED_WORD(x)`, a sign extension by hand defined in `infocom.h`, for each
  `(signed_word)x`;
- a mask in each narrowing cast of something wider: `(word)(e & 0xFFFF)`,
  `(byte)(e & 0xFF)`.

Run it again after changing the source. It should list only five casts in
macros, each harmless: two in `options.c` and two in `prop.c` (the lengths of
properties, at most 64) whose values fit, and `(word)TIME_FUNCTION` in
`czio.c`, stored straight into a `word`.

The `-d` trace prints with `%lx`, since `%lX` prints in decimal. `>>` on a
negative `int` is a logical shift, but ITF never shifts a negative number:
`arithmetic_shift` (`plusfns.c`) shifts the complement of a negative value
and complements the result, and the other shifts that `tools/audit-acorn-c.py`
lists are of values that cannot be negative ([Acorn C's language and
library][language]).

## Files and speed

Every file operation and every character on the screen is a call to the BBC
Micro's MOS across the Tube, and Acorn C's stdio makes one a byte
([Speed][speed]). So on Panos CambZ opens no files with stdio:

- **The story** is read whole with `GetFileInformation` and `LoadFile`
  (`open_file` in `czfile.c`), and `story_seek` and `story_read` stand in for
  `fseek` and `fread`. `fread` from a DFS floppy took 0.9 ms a byte, so
  Adventure's 66 KB took about 18 s.
- **Saved games** are made in memory and written with `SaveFile`, and restored
  with `LoadFile` (`save_open` to `save_close`). The file is the same as ITF's
  on any machine.
- **The title** is loaded with `LoadFile` and sent to the screen in one write.

This also avoids a fault of Panos: run from a command file, `fopen` of a disc
file fails, and Panos may then panic with "Store.SystemDeallocate fails"
([Panos commands][commands]). How to call these from C is in [Calling Panos's own
procedures from C][calling].

## Batch mode, for testing

- **`-b`**: a fixed random seed (`seed_random` in `czio.c`), no `[MORE]`, and input
  echoed. Transcripts then depend only on the story and the commands.
- **`-i FILE`**: read the commands from a file instead of the keyboard. Panos's
  own `-input` redirection is for its utilities, and a C program cannot rely on it.
- Options may be in several arguments (`main` in `cambz.c`).
- All keyboard input goes through `cz_input_char` (`czio.c`), which reads the file
  in batch mode, `GET_CH` for a single key, or `getchar`.
- The single-key read of versions 4 and 5 (`plusfns.c`) ends the game at the end
  of the input, as the line read did, instead of looping for ever.
- A `` ` `` in the commands is a key not pressed in a timed read: the time runs
  out there at once (`wait_for_key` in `plusfns.c`).

## The screen and keyboard on Panos

The Panos routines are at the end of `czio.c`, under `#ifndef HOST`, and
`machine.h` names them. In batch mode each one is the default routine, so the
transcripts stay the host's. How the VDU drivers and the keyboard are reached
from C is in [The screen from C][screen] and [The keyboard from C][keyboard].

- **The screen** is MODE 0, 80 columns by 32 lines, written through `rawvdu:`.
  It was MODE 3, 25 lines, until version 5 games: MODE 3 leaves two blank scan
  lines between lines of text, which break an upper window in inverse, such as
  Zokoban's, into stripes. MODE 0 has the same characters with no gaps. A
  character in the last column of a text window's last line makes the VDU
  drivers scroll it at once, so the lower window wraps a column short, and the
  upper window's last character is written as under Bugs fixed.
- **The windows** are VDU text windows (VDU 28), so the VDU drivers scroll the
  lower window by themselves. In versions 1 to 3 the status line, in inverse
  (VDU 17), is the screen's first line, outside the lower window. A line or a
  window is erased by making it a text window and clearing that (VDU 12). Where
  the cursor is comes from the VDU drivers (OSBYTE 134), so text that Panos
  echoes is counted too.
- **Keys.** Whenever CambZ has the screen (`own_keys`) it reads single keys
  with OSBYTE 129 and echoes them itself, in every version, and edits a line
  itself, DELETE rubbing out. A program run from a command file has the command
  file as its standard input, so a version 3 game reading lines with `getchar`
  met the end of the file and stopped ([Panos commands][commands]). In a line,
  keys outside ASCII and control characters are ignored; ITF ended the line at
  a cursor key.

  | Z-machine | Panos |
  |---|---|
  | cursor keys 129 to 132 | OSBYTE 4,1, which gives the BBC's 139, 138, 136 and 137 |
  | f1 to f9, 133 to 141 | OSBYTE 225,192, which gives 192 to 201 for f0 to f9 |
  | a timed read, in tenths of a second (`ONE_SECOND`) | OSBYTE 129, in centiseconds |
  | ESCAPE, 27 | OSBYTE 229,1 |

  All three OSBYTEs are put back when CambZ ends. Without 229, Panos would end
  the program at ESCAPE, with "Fatal event: Escape", leaving the text window and
  the keys as CambZ set them; a game is left with its own `quit`.
- **The time** is Panos's `BinaryTime`, in centiseconds.
- Output is sent before each wait for a key (`FLUSH_IO`).
- **The title screen** is a picture in MODE 0, drawn before the story is loaded
  (`INIT_IO` comes before `open_file` in `main`), so that it is on the screen
  while the story loads. When the game first uses the screen, it has loaded:
  "Press SPACE BAR to continue." goes on the picture's bottom row, and the
  picture stays until SPACE (or ESCAPE) is pressed, keys pressed while it
  loaded being forgotten (OSBYTE 21), then is cleared (MODE 0 again)
  (`panos_end_title`). Leaving CambZ, as after an error, clears it at once. `tools/make-title.py` makes it on the host from `docs/images/`. It
  holds the VDU codes that draw the picture, compressed: each 8 by 8 cell is
  character 128 defined (VDU 23) and printed, hidden by the palette until the end
  (VDU 19) ([The screen from C][screen]). The program loads the file with
  `LoadFile`, expands it (LZSS) in memory, and sends the codes to `rawvdu:` in
  one write (`panos_title` in `czio.c`), so it knows nothing of the picture, and
  it reads the file through Panos, from any filing system. CambZ's own picture,
  of a punt below King's College, is 27 KB of codes and 16.0 KB on the disc. At
  a real machine's speed an earlier picture (24 KB of codes in 13.6 KB) took
  8.8 s: 2.7 s to load, 1.3 s to expand and 4.8 s to draw.
- **A story's own picture.** CambZ first looks for a picture beside the
  story, with the story's name and the type `-pic`: `adfs::0.$.games.advent-dat`
  has `adfs::0.$.games.advent-pic`. Next it looks for `title-dat` beside the
  story, and last for `title-dat` beside the program, which is CambZ's own.
  `cambz-disc` makes a game's from its picture in `games/GAME/`, and
  `tools/make-title.py --out` the test disc's.
  On ADFS and NFS a new type such as `-pic` needs nothing, but on DFS it needs a
  letter of its own, which Panos does not have for `-pic` ([Files][files]); so on
  a game's own floppy the picture is `title-dat`.
- **Names of saved games** may hold the characters of Panos's names
  (`-`, `$`, `&`, `@`, `_`), as in `adfs::0.$.games.advent1-dat`; ITF took
  only letters, digits, `/`, `:` and `.`.

## The discs

`tools/make-discs.sh` makes them ([Making Panos discs][discs]).

- **The program's disc**, `cambz-VERSION.ssd`, such as `cambz-2026_1.ssd`: the program, CambZ's title,
  `install` and `readme-txt`.
- **A disc for each game**, `adventure-VERSION.ssd` and the others: the story, its
  picture as `title-dat`, `install` and `readme-txt`. From floppies, CAMBZ is in
  drive 0 and the game in drive 1: `set dir dfs::1`, then `dfs::0.cambz
  advent-dat`. `make-discs.sh` makes them with `cambz-disc`
  (`tools/cambz_disc/`), which makes one for any story.
- **A game too big for one side** of a disc, about 200 KB with the rest, is in
  two parts, `part1-dat` and `part2-dat`, on the two sides of a double-sided
  disc, which Panos sees in drive 1 as `dfs::1` and `dfs::3`. It is played once
  installed: `install` joins the parts with `copy part1-dat,<Other>.part2-dat
  -to <Dir>.NAME-dat`, as `copy` appends each file after the first to the one it
  makes. Its `.key Dir[...],Other[dfs::3]` declares two arguments, `-dir` and
  `-other`, the other side (`dfs::2` with the disc in drive 0).
- **Installing.** Each `install` copies from the current directory to a hard
  disc or file server, by default `adfs::0.$.games` (`install -dir
  nfs::$.games` for another), the program and the games into one directory,
  where `cambz advent-dat` plays. There a game's picture is `STORY-pic` and its
  readme `STORY-txt`, so that games can share the directory.
- **No command file to play a game.** After a game run from a command file
  named like its story (`e.dejavu` playing `d.dejavu`), every later command
  file fails with "Channel" ([Panos commands][commands]).
- **The readmes** fit on the screen with the command that shows them, `copy
  readme-txt`, Panos having no `type` command.
- **Zips for an Econet file server**, made by `make-discs.sh archives` with
  oaknut, which keeps Acorn's file information in them (a SparkFS extra field):
  the program in `CambZ`, every game whole in `CambZ` too, and the source in
  `CambZSrc`. On a file server, as on ADFS, Panos keeps `name-type` as the file
  `name` in the directory `_type`, so the zips are laid out that way, and a game
  too big for a floppy needs no splitting. Each file is of RISC OS type Text,
  as Panos makes every file, and dated 1986. They are not yet tried on a server.
- **The source disc**, `cambz-source-VERSION.dsd`, and **the test disc**,
  `cambz-test.dsd`, for building and checking CambZ on Panos.

## Bugs fixed

- **Text printed before a window was erased came back after it**
  (`do_clear_screen` in `plusfns.c`). A single key read shows the text
  waiting in the print buffer without emptying it, to be printed again in
  the same place; a window erased in between had it printed on the cleared
  screen: Christminster's "[press a key to begin]" and SameGame's "[Press any
  key to begin]" stayed. The buffer is now emptied first. In version 5 the
  cursor goes to the top left-hand corner of the window erased, and -2 clears
  the screen without joining the windows, as the Standard has them.
- **The lower window's cursor kept its place when the screen was split**
  (`split_screen` in `enhance.c`), unless the upper window covers it. ITF sent
  it to the bottom line each time, so a game that splits the screen for its
  status line each turn, as Christminster does, left the prompt alone at the
  bottom, below text printed from the top of a cleared screen.
- **Fonts** (`set_current_font` in `plusfns.c`): a font CambZ has not is
  refused with 0, as the Standard has it, so that games do without it. ITF
  took any, and SameGame drew its box in font 3, character graphics, which
  came out as letters. Fonts 1 and 4 are the screen's own.
- **Opcodes of Standard 1.0 that ITF had not.** The auxiliary forms of `save`
  and `restore`, with a table, a length and a name (`aux_save` and
  `aux_restore` in `czfile.c`), which SameGame keeps its high scores with: ITF
  took them for a whole game saved or restored, and asked for a file name. The
  name is made a Panos one, "SAMEGAME.AUX" `samegam-txt`, in the current
  directory: not `-dat`, which the story is, often by the same name, and of
  the other types a DFS floppy holds, `-txt` is the least strange. `print_unicode` and `check_unicode` (`plusfns.c`) know the
  printable ASCII characters only. The header now gives the revision of the
  Standard followed, 1.0 (`init_interpreter` in `interp.c`), which ITF left 0,
  and SameGame warned of.
- **A timed read's routine** (`std_rtn` and `adv_rtn` in `jump.c`). Returning
  to `special_gosub`, the routine left its value off the stack, so the page
  saved under it was taken for the value and the next word for the page, and
  the program went astray: "Internal Error #21" in ZSnake, the first time a
  key was not pressed in time. In batch mode a `` ` `` in the commands is a key
  not pressed (`wait_for_key` in `plusfns.c`), for the ZSnake test.
- **Arguments beyond a routine's locals** are dropped without a word (`gosub4`
  in `plusfns.c`). ITF printed "Bad optional num", which Curses prints a dozen
  times on entering a room.
- **The upper window is not buffered** (`print_char` in `print.c`), so that a
  line as wide as the screen is not wrapped; and the header gives games the
  screen's whole width, 80 (`interp.c`), where ITF gave one column fewer. The
  lower window still wraps a column short. The last column of the upper
  window's last line is written by making the text window a line deeper for
  that character (`panos_last_column` in `czio.c`), since the VDU drivers
  scroll a window as soon as its last column is written; CambZ keeps the
  cursor's place to know when (`panos_x`, `panos_y`).
- **Undo** (`save_context` and `restore_context` in `plusfns.c`) keeps the
  number of arguments the routine was given, which ITF did not, so that after
  an undo `check_arg_count` was answered for the routine that undid. It keeps
  up to eight levels, made as they are needed, the oldest given up when there
  is no memory for another; ITF kept one.
- **Output stream 3** (`io_mode` in `plusfns.c`, `print_char` and `new_line`
  in `print.c`): ITF wrote a 0 after the text, over the game's own bytes; wrote
  ZSCII 0, which is no character; left out a new line, which is 13; and kept
  one stream, where a game may open 16, one inside another.
- **Properties of length 64** (`PLUS_PROPERTY_LENGTH` in `infocom.h`): a length
  of 0 in the second size byte is 64.
- **`get_prop_len 0`** (`prop.c`) is 0. ITF read the byte before the story.
- **The lower window's cursor, kept when a version 5 game writes in the upper
  window** (`set_current_window` in `enhance.c`). ITF chose the upper window
  first and saved the cursor after; on Panos choosing a window, a VDU text
  window, moves the cursor into it, so the cursor saved was on the status line,
  and after the first turn every line was written there. It is now saved first.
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

CZECH passes all its 425 tests, and Praxix all of its own, `specfixes`
included.

`tests/ext.z5`, made by `tools/make-ext-test.py`, is a story assembled by hand
that tries the extended opcodes above. `tests/zsnake` plays ZSnake, with keys
not pressed in time.

`tools/check-panos.sh` plays the same tests on an emulated machine, with the
program `tools/build-panos.sh` built, and compares each transcript with the
host's: they should be the same, byte for byte. How the emulated machine is
driven is in [Driving Panos with Beebium][driving]; to time CambZ, use a machine
the console did not start, since the console's serial copy of the output holds
it to 19200 baud ([Speed][speed]).

The test disc holds no empty file (`czech.cmds` is a blank line): oaknut's
catalogue of one leads Acorn DFS to save the next file over others ([Making
Panos discs][discs]).

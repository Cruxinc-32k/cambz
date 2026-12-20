# Porting ITF 4.02 beta to Panos

What CambZ changes in the InfoTaskForce interpreter, and why. The original is
`original/itf-4.02beta/`; `src/` began as an unchanged copy of it (commit
"Copy the source of ITF 4.02 beta into src/, unchanged"), so `git diff` against
that commit shows every change. Changes in the source are marked `CambZ:`.

## For the host build

- **`dclproto` never declares prototypes** (`infocom.h`). Under `__STDC__` it
  declared them, and with the generic `Void` of `machine.h`, which is `int`, a
  prototype `( Void )` takes one argument. Acorn's compiler has no prototypes, so
  without them the host builds the same program.
- **A default `RCFILE`** (`machine.h`): the generic configuration had none.

## Batch mode, for testing

- **`-b`**: a fixed random seed (`seed_random` in `io.c`), no `[MORE]`, and input
  echoed. Transcripts then depend only on the story and the commands.
- **`-i FILE`**: read the commands from a file instead of the keyboard. Panos's
  own `-input` redirection is for its utilities, and a C program cannot rely on it.
- Options may be in several arguments (`main` in `infocom.c`).
- All keyboard input goes through `cz_input_char` (`io.c`), which reads the file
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

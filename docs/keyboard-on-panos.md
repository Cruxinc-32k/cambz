# Reading the keyboard from C under Panos

What a C program can do with the keyboard under Panos 1.40, beyond the line
input of `getchar()`. Measured on Beebium 0.27.0's emulation of the 32016 Second
Processor (preset `model-b-plus-32016-copro`, speed 10) by `probes/keys.c`, which
`tools/probe-keys.sh` compiles and presses keys at. Not yet tried on a real machine.

## In short

Single keys, without echo and without RETURN, can be read in two ways, and both work:

- **`OSByte` call 129**, which is BBC BASIC's `INKEY`: it reads a key, waiting at
  most a given number of centiseconds. It is also the only way found to time out.
- **The device `rawkb:`**, opened with `fopen` and read with `getc`: each key
  arrives at once, untranslated and unechoed. It cannot time out.

`OSByte` call 128 with X=255 says how many keys are waiting. `getchar()` from
`kb:` still works afterwards, with its echo and editing.

`OSByte` is declared like `BinaryTime`; its results come first, then A, X and Y:

```c
extern int OSByte() asm;
unsigned int r1, r2;   /* the 6502's X and Y after the call */
int cbit;              /* its carry */
st = OSByte(&r1, &r2, &cbit, a, x, y);    /* 0 on success */
```

## What was measured

| Test | Call | Result |
|---|---|---|
| Keys waiting | `OSByte(..., 128, 255, 0)` | `r1` is the number of keys in the keyboard buffer: 1 after one key was typed, 2 after two |
| Read a key | `OSByte(..., 129, cs & 255, cs >> 8)` | A key: `r1` is its code and `r2` is 0. No key within `cs` centiseconds: `r2` is 255. A timeout of 100 took 100 cs by `BinaryTime`. Keys typed before the call are returned at once |
| Cursor keys as codes | `OSByte(..., 4, 1, 0)`, then 129 | left 136, right 137, down 138, up 139, COPY 135, as on a BBC Micro. `OSByte(...,4,0,0)` restores editing |
| Function keys as codes | `OSByte(..., 225, 128, 0)`, then 129 | f0 128, f1 129. `OSByte(...,225,1,0)` restores them |
| ESCAPE as a key | `OSByte(..., 229, 1, 0)`, then 129 | ESCAPE gave 27, and the program went on. `OSByte(...,229,0,0)` restores it |
| `rawkb:` | `fopen("rawkb:","r")`, `getc` | `x`, `y` and RETURN gave 120, 121 and 13, each as soon as it was typed: the library does not wait for a line. Nothing was echoed |
| `getchar()` afterwards | | "hello" and RETURN gave 5 characters and 10, echoed |

**ESCAPE, when call 229 has not made it a key**, does not come back from OSBYTE
129: Panos ends the program at once with "+++ Fatal event: Escape / +++
Detected by module Event", and whatever it set, such as a text window or OSBYTE
4 and 225, stays set (measured with CambZ). That message is the default handler
of Panos's event 6; a program can install its own with `DeclareEventHandler` in
module Handler, Panos Programmer's Reference Manual, chapter 12 (found by
Beebium's developers, not tried). CambZ uses call 229 instead.

Not yet measured: ESCAPE inside `rawkb:`, and whether `OS_RDCH` (SVC 5, Panos
Technical Reference 2.1.6) has a C-callable name.

## For CambZ

The Z-machine's input maps onto these as follows:

| Z-machine | Panos |
|---|---|
| `read_char` (versions 4 and 5) | OSBYTE 129 with a long timeout, repeated, or `getc` on `rawkb:` |
| `read_char` and `read` with a timeout (versions 4 and 5) | OSBYTE 129, with the timeout in centiseconds. The Z-machine counts tenths of a second |
| Cursor keys 129 to 132 (up, down, left, right) | OSBYTE 4,1. The BBC's 139, 138, 136 and 137 need translating |
| Function keys f1 to f12, 133 to 144 | OSBYTE 225. With 225,128 f1 to f9 give 129 to 137, and f8 and f9 the codes of the left and right cursor keys; CambZ uses 225,192, so f0 to f9 give 192 to 201, and maps f1 to f9 to 133 to 141 |
| Whole lines (`read`) in version 3 | `getchar()`, as now. Or edit the line ourselves over OSBYTE 129, which `read` with a timeout needs in versions 4 and 5 |

A program that changes OSBYTE 4, 225 or 229 must restore them before it ends,
or Panos's own line editor and ESCAPE will be affected after it.

## Driving the probe: what was learned

- **The console's `--prompt` matches text at the end of the output**: a prompt
  followed by a newline is not seen. The probe prints `T1 ready>` and flushes,
  without a newline.
- **Panos's prompt `->` is not seen when it follows other text on the line.** End a
  program's output with a newline, so that `->` starts a line.
- **Hold a key for 0.01 real seconds at speed 10.** 0.1 s is a full emulated second,
  long enough for the MOS to auto-repeat it: COPY came twice.
- **The linker ignores case**, so a function of the probe's named `osbyte` clashed
  with Panos's `OSByte` ("multiply defined"). The probe's functions are prefixed `pr_`.
- `tools/press.py` presses keys at the console's machine through the Beebium client:
  text, or keys by name (cursor keys, COPY, ESCAPE, f0 to f9) by their keyboard matrix
  positions.

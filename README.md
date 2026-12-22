<!-- Made from README.md.j2 by tools/generate_readme.py: edit that, not this. -->
# CambZ

![Adventuring on the Cam](docs/images/CambZ%20Punting%20Beneath%20King's%20College.png "Adventuring on the Cam")

CambZ is a Z-machine interpreter for Acorn's Panos, the operating system of the
BBC Micro's 32016 Second Processor (the Acorn Cambridge Co-Processor). It plays
Infocom's games and others written for the Z-machine, versions 1 to 5, in an 80
column text screen, and shows a picture in MODE 0 while a game loads.

It is a port of ITF, the InfoTaskForce interpreter, version 4.02 beta (1992),
compiled under Panos 1.40 by Acorn's own C compiler, cc 1.6, in K&R C, as it
could have been in 1986. It was developed and tested in the
[Beebium](https://github.com/rob-smallshire/beebium) emulator; it has not yet
been tried on a real machine.

## Playing

The discs are published with each
[release](https://github.com/rob-smallshire/cambz/releases). CambZ comes on its
own floppy, and each game on another. Each disc's name has the version, such as
`cambz-2026_1.ssd` for 2026.1:

| Disc | Holds |
|---|---|
| `cambz-VERSION.ssd` | the program, `install` and a readme |
| `cambz-source-VERSION.dsd` | the source, with `install` and `build`, to build CambZ under Panos |
| `adventure-VERSION.ssd` | Adventure |
| `catseye-VERSION.ssd` | Cat's Eye |
| `dejavu-VERSION.ssd` | Déjà Vu |
| `moonglow-VERSION.ssd` | Moonglow |
| `905-VERSION.ssd` | 9:05 |
| `balances-VERSION.ssd` | Balances |
| `shade-VERSION.ssd` | Shade |
| `zokoban-VERSION.ssd` | Zokoban |
| `zsnake-VERSION.ssd` | ZSnake |
| `samegame-VERSION.ssd` | SameGame |
| `photopia-VERSION.dsd` | Photopia: a game too big for a single-sided floppy, to be installed on a hard disc or file server |
| `minster-VERSION.dsd` | Christminster: a game too big for a single-sided floppy, to be installed on a hard disc or file server |
| `curses-VERSION.dsd` | Curses: a game too big for a single-sided floppy, to be installed on a hard disc or file server |

Each game's disc also has `install` and a readme, which names its author.

For an Econet file server there are three zips instead, with every game whole:

| Zip | Holds |
|---|---|
| `cambz-VERSION.zip` | the program and a readme, in a directory `CambZ` |
| `cambz-games-VERSION.zip` | all the games, and `games-txt`, which lists them, in `CambZ` too |
| `cambz-source-VERSION.zip` | the source and `build`, in `CambZSrc`, to build on the server |

Copy them to the server and unpack them there with SparkFS, SparkPlug or another
archiver that keeps Acorn file information, the program and the games in the
same place. Then, in Panos, if `CambZ` is at the root of the server:

```
set dir nfs:$.CambZ
cambz minster-dat
```

Panos keeps `minster-dat` on a file server as the file `minster` in a directory
`_dat`, and so for its other types; the zips are laid out to suit.

With two floppy drives, put CambZ in drive 0 and the game in drive 1, and at
the Panos prompt type:

```
set dir dfs::1
dfs::0.cambz advent-dat
```

To play from a hard disc or an Econet file server, run `install` from each
floppy, CambZ's and the game's: each copies from the current directory, by
default to `adfs::0.$.games` (`install -dir nfs::$.games` for another
directory). Then:

```
set dir adfs::0.$.games
cambz advent-dat
```

Type commands at the `>` prompt and press RETURN; `quit` leaves. A saved game's
name ends in `-dat`, such as `game1-dat`. `copy readme-txt` shows a disc's
readme.

Any Z-machine story of versions 1 to 5 will play: give its Panos name, with the
type `-dat`. A picture for it may go beside it with the type `-pic` (or, on a
DFS floppy, as `title-dat`).

## Making game discs for other Z-machine games

`cambz-disc` makes a disc like those above from any Z-machine story file of
versions 1 to 5, whether written in Infocom's ZIL or in Inform, and, if you
like, a picture: the story, its picture, the installer and a readme. It asks
for anything not given as an option (the name on the disc, the title, the
author, the year, a line about the game and whether it saves), offering a
default from the story in brackets, which RETURN takes. `--no-input` takes the
defaults without asking. `uv run cambz-disc --help` gives all the options;
`uv tool install .` puts `cambz-disc` on your path.

### A story file, with a picture of your own

The release's Adventure disc is made this way. `tools/fetch-stories.sh` fetches
`advent.z3` from the IF Archive; the picture, drawn for CambZ, is in this
repository. Being black and white, it is made 1-bit by `--dither threshold`.
A story file carries no author or year, so they are typed in:

```
$ uv run cambz-disc external/stories/advent.z3 --art docs/images/stories/advent.png \
      --dither threshold --preview advent-preview.png
advent.z3: version 3, release 1, serial 151001, 66,414 bytes
picture: advent.png, 1402 by 1122, made 1-bit by threshold: 26,379 bytes of VDU codes in 16,654
preview: advent-preview.png
Name on the disc [advent]:
Title [Advent]: ADVENTURE
Disc title [ADVENTURE]:
Author: Jesse McGrew
Year: 2015
About the game: Adapted from Adventure by Willie Crowther and Don Woods (1977).
Can the game be saved? [Y/n]:
made advent.ssd: ADVENTURE, with advent-dat, its picture, install and readme; 467 sectors free
to play, with CAMBZ in drive 0 and this in drive 1: set dir dfs::1, then dfs::0.cambz advent-dat
```

`advent-preview.png` is the picture as CambZ shows it while the game loads:

![Adventure's picture as CambZ shows it](docs/images/examples/advent-preview.png)

### A Blorb, with its own cover

A story may come as a Blorb file (`.zblorb`): a package of the story with,
often, a cover picture and details such as its title and author. Given a Blorb,
`cambz-disc` takes the details as its defaults, and the cover as the picture
unless `--art` gives another. Here is
[Glass](https://www.ifarchive.org/if-archive/games/zcode/Glass.zblorb), by
Emily Short, from the IF Archive, where every answer is RETURN:

```
$ uv run cambz-disc Glass.zblorb --preview glass-preview.png
Glass.zblorb: version 5, release 1, serial 061008, 184,320 bytes
  from its Blorb: Glass, by Emily Short, 2006, with a cover
picture: the Blorb's cover, 960 by 960, made 1-bit by floyd: 22,648 bytes of VDU codes in 6,578
preview: glass-preview.png
Name on the disc [glass]:
Title [Glass]:
Disc title [GLASS]:
Author [Emily Short]:
Year [2006]:
About the game [A fractured fairy tale]:
Can the game be saved? [Y/n]:
a saved game takes 87 sectors, and this disc has 47 free: the readme says to save on another disc, or to install the game
made glass.ssd: GLASS, with glass-dat, its picture, install and readme; 47 sectors free
to play, with CAMBZ in drive 0 and this in drive 1: set dir dfs::1, then dfs::0.cambz glass-dat
```

The cover is made 1-bit by `floyd`, which `auto` chooses for a picture with
shades of grey. Glass fills most of its disc, so a saved game, 87 sectors, does
not fit beside it: the readme says to save on another disc, giving its drive,
as `save` then `dfs::0.glass1-dat`, or to install the game on a hard disc or
file server.

Without `--art` or a Blorb's cover, the disc has no picture of its own, and
CambZ shows its title while the game loads.

### Pictures

The picture can be in any common format, such as JPEG or PNG, and in colour.
It is fitted to the screen's shape, 5 by 4 (`--fit pad`, `crop` or `stretch`,
`--align` to keep an edge, `--crop` to choose a part first), and made black and
white: `threshold` for black and white art, `floyd` for photographs and
paintings, `ordered` for a regular pattern that packs smaller, or `auto` to
choose.

To see the picture as CambZ will show it, without a BBC Micro or an emulator,
give `--preview` a file name: it saves the screen as a PNG, MODE 0's 640 by 256
black and white pixels with each row doubled, 640 by 512, to give the screen's
shape. The disc is made as well, so try `--dither`, `--fit` and `--crop` with
`--preview` and `--force` until the picture looks right.

### Big games

A story too big for one side of a disc, about 200 KB, such as Christminster,
goes in two parts on the two sides of a double-sided disc, `NAME.dsd`. It is
played once installed: its `install` joins the parts on the hard disc or file
server.

## Building

The discs are made on a modern machine, with [uv](https://docs.astral.sh/uv/)
for the Python tools and [oaknut](https://pypi.org/project/oaknut-disc/) for
the DFS images:

```sh
tools/fetch-stories.sh          # the stories and the conformance tests, from the IF Archive
tools/build-panos.sh            # build CambZ with Acorn's compiler, on an emulated machine
tools/make-discs.sh program     # dist/cambz-VERSION.ssd, such as cambz-2026_1.ssd
tools/make-discs.sh games       # dist/adventure-VERSION.ssd and the others
tools/make-discs.sh archives    # dist/cambz-VERSION.zip and the others, for Econet
```

`tools/build-panos.sh` does what someone with the source disc would do on a
real machine: it puts `dist/cambz-source-VERSION.dsd` in the drive, runs its `install`
to copy the source to the hard disc, and runs `build` there, compiling each
module with `cc` and linking them. It takes about four minutes with Beebium at
ten times a real machine's speed.

## Testing

The same source builds on the host, with the options that make clang behave
most like Acorn's compiler:

```sh
tools/check-host.sh             # build with make, play each test, compare transcripts
tools/check-panos.sh            # play the same tests on Panos; the transcripts must match
uv run pytest tests             # test cambz-disc
```

The tests play Adventure, Cat's Eye, Déjà Vu and ZSnake, the conformance tests
CZECH and Praxix, and `ext`, a story of CambZ's own that tries the opcodes ITF
lacked, from `tests/NAME.cmds`, and compare each transcript with
`tests/NAME.out`. Either script takes the names of the tests to play, such as
`tools/check-panos.sh czech praxix ext`.

GitHub Actions builds CambZ under Panos for every change and plays CZECH, Praxix
and `ext`, on the host and in Panos, but not the games; for a version's tag it
publishes the discs as a release (`.github/workflows/build.yml`).

## Versions and releases

The version, such as 2026.1, is the year and the release within it, kept by
[bump-my-version](https://github.com/callowayproject/bump-my-version) in
`.bumpversion.toml`. `src/version.h` gives it to the program, which shows it
when run without a story, to the program disc's title and readme, and to the
discs' names (`tools/version.sh`). To make a release:

```sh
uvx bump-my-version bump n      # or bump year, for the first in a new year
git push --follow-tags
```

## The source

| | |
|---|---|
| `src/` | the interpreter; the Panos screen and keyboard are at the end of `czio.c` |
| `original/` | the three ITF releases CambZ was chosen from, as they were |
| `panos/` | the source disc's command files, `install` and `build` |
| `tools/` | the build, the tests, the discs, the title pictures, and the tools that find and fix the compiler's faults; `cambz_disc/`, the package of `cambz-disc` |
| `tests/` | the commands and the expected transcripts; `ext.z5`, made by `tools/make-ext-test.py` |
| `.github/workflows/` | the build, the tests and the release, in GitHub Actions |
| `.bumpversion.toml` | where the version is kept |
| `games.toml` | the games, for their discs, their zip and this README |
| `README.md.j2` | this README's source: `tools/generate_readme.py` makes `README.md` from it, and a pre-commit hook (`uv run pre-commit install`) keeps it up to date |
| `docs/` | why ITF 4.02 was chosen, and the pictures |

[PORTING.md](PORTING.md) says what CambZ changes in ITF and why. What the port
taught about Panos, Acorn's C compiler and the Tube in general is in
[acorn-32016-notes](https://github.com/rob-smallshire/acorn-32016-notes), shared
with the port of Cambridge Chess.

## Licence

CambZ's own work is under the MIT License. ITF's code, in `original/` and the
parts of `src/` that come from it, was distributed without a stated licence and
is not covered; nor are the stories, which belong to their authors. See
[LICENSE](LICENSE).

CambZ was ported by Robert Smallshire and Claude Opus, 2026.

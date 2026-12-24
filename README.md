<!-- Made from README.md.j2 by tools/generate_readme.py: edit that, not this. -->
# CambZ

[![Adventuring on the Cam](docs/images/cambz-punting-1000.png "Adventuring on the Cam")](docs/images/CambZ%20Punting%20Beneath%20King's%20College.png)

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
own floppy, and each game on another. Each disc's name has the version, 2026.4:

| Disc | Holds |
|---|---|
| `cambz-2026_4.ssd` | the program, `install` and a readme |
| `cambz-source-2026_4.dsd` | the source, with `install` and `build`, to build CambZ under Panos |
| `905-2026_4.ssd` | 9:05 |
| `adventure-2026_4.ssd` | Adventure |
| `balances-2026_4.ssd` | Balances |
| `catseye-2026_4.ssd` | Cat's Eye |
| `dejavu-2026_4.ssd` | Déjà Vu |
| `moonglow-2026_4.ssd` | Moonglow |
| `samegame-2026_4.ssd` | SameGame |
| `shade-2026_4.ssd` | Shade |
| `zokoban-2026_4.ssd` | Zokoban |
| `zsnake-2026_4.ssd` | ZSnake |
| `curses-2026_4.dsd` | Curses: a game too big for a single-sided floppy, to be installed on a hard disc or file server |
| `minster-2026_4.dsd` | Christminster: a game too big for a single-sided floppy, to be installed on a hard disc or file server |
| `photopia-2026_4.dsd` | Photopia: a game too big for a single-sided floppy, to be installed on a hard disc or file server |

Many of the games can be played from a floppy, but each game's disc also has
an `install` script, to install it from the floppy onto a hard disc, and a
readme. The double-sided games must be installed: `install` joins their two
parts on the hard disc.

### Starting Panos

CambZ runs under Panos, on a BBC Micro with a 32016 Second Processor. Start
Panos from the BBC Micro's prompt by typing:

```
*PANOS
```

Panos then shows its own prompt, `->`, at which the commands below are typed.

### Playing from floppies

With two floppy drives, put CambZ's disc in drive 0 and the game's in drive 1,
and type:

```
set dir dfs::1
dfs::0.cambz advent-dat
```

### Installing CambZ on a hard disc

Put CambZ's disc in drive 0 and type:

```
set dir dfs::0
install
```

It makes the directory `adfs::0.$.games` and copies CambZ there. To put it
somewhere else, name the directory: `install -dir adfs::0.$.cambz`.

### Installing a game on a hard disc

Put the game's disc in drive 1 and type:

```
set dir dfs::1
install
```

It copies the game to `adfs::0.$.games`, beside CambZ. If CambZ went somewhere
else, give the same directory: `install -dir adfs::0.$.cambz`. For a
double-sided game, the other side is drive 3, and `install` joins the two parts.

### Playing from a hard disc

```
set dir adfs::0.$.games
cambz advent-dat
```

### Installing to and playing from an Econet file server

For a file server there are three zips instead of the discs, with every game
whole:

| Zip | Holds |
|---|---|
| `cambz-2026_4.zip` | the program and a readme, in a directory `CambZ` |
| `cambz-games-2026_4.zip` | all the games, and `games-txt`, which lists them, in `CambZ` too |
| `cambz-source-2026_4.zip` | the source and `build`, in `CambZSrc`, to build on the server |

The zips keep Acorn's file information. On a RISC OS file server, unzip them
with !SparkFS or !SparkPlug, the program and the games into the same place.
For an emulated Level 3 File Server, copy them onto its ADFS disc image's AFS partition
with a tool such as oaknut's `disc`, which
[uv](https://docs.astral.sh/uv/getting-started/installation/) installs with
`uv tool install oaknut-disc`:

```
disc cp -r cambz-2026_4.zip:CambZ server.dat:afs:$
disc cp -r cambz-games-2026_4.zip:CambZ server.dat:afs:$
```

The files are copied as user Syst, whose quota must have room for them: about
900 KB, with the source. `disc afs init` gives Syst too little by default, so
give it more when making the partition, such as
`disc afs init --disc-name Server --user Syst:S:4MiB server.dat`.

Panos keeps `minster-dat` on a file server as the file `minster` in a directory
`_dat`, and so for its other types; the zips are laid out to suit. Then, in
Panos, if `CambZ` is at the root of the server:

```
set dir nfs:$.CambZ
cambz minster-dat
```

### In-game commands and saving progress

While a game loads, CambZ shows its picture, or its own. Once the game has
loaded, press SPACE to begin.

Type commands at the `>` prompt and press RETURN; `quit` leaves. To save, type
`save` and a name ending in `-dat`, such as `game1-dat`; games are saved in the
current directory. `copy readme-txt` shows a disc's readme.

Any Z-machine story of versions 1 to 5 will play: give its Panos name, with the
type `-dat`. A picture for it may go beside it with the type `-pic` (or, on a
DFS floppy, as `title-dat`).

## Making game discs for other Z-machine games

`cambz-disc` makes a disc like those above from any Z-machine story file of
versions 1 to 5, whether written in Infocom's ZIL or in Inform, and, if you
like, a picture: the story, its picture, the installer and a readme, with the
game as a zip and an ADFS floppy beside it for a hard disc or a file server.
There are two ways to use it:

- [**With a template**](#with-a-template): `cambz-disc template` writes a
  file of the game's settings, `game.toml`; you edit it in a text editor; and
  `cambz-disc --options game.toml` makes the disc. To change something, edit
  the file and make the disc again.
- [**On the command line**](#on-the-command-line): give the story and the
  settings in one command, and `cambz-disc` asks for anything not given.

Either way, [give each game a folder of its own](#a-folder-for-each-game).

### Installing cambz-disc

`cambz-disc` is written in Python and installed with
[uv](https://docs.astral.sh/uv/getting-started/installation/), which brings
its own Python. Install uv first, then `cambz-disc`, either straight from
GitHub:

```
uv tool install git+https://github.com/rob-smallshire/cambz
cambz-disc --help
```

or, without Git, as on Windows, from GitHub's zip of it:

```
uv tool install https://github.com/rob-smallshire/cambz/archive/refs/heads/master.zip
cambz-disc --help
```

or from a clone of this repository, which the examples below use:

```
git clone https://github.com/rob-smallshire/cambz.git
cd cambz
uv tool install .
cambz-disc --help
```

This puts `cambz-disc` in `~/.local/bin`; if your shell does not find it, run
`uv tool update-shell` once and open a new terminal. To update it, run the same
`uv tool install` with `--reinstall` (in a clone, after `git pull`);
`uv tool uninstall cambz` removes it. In a clone, `uv run cambz-disc` runs it
without installing it.

### A folder for each game

Make a folder for each game and work in it. Every game's settings file is
called `game.toml`, so two games in one folder would need the same file. With
a folder each, a game's settings, its story and picture, if they are files, and
the disc, zip and ADFS floppy made from them stay together. `cambz-disc
template` will not replace a `game.toml` that is there already, unless given
`--force`. `cambz-disc --options game.toml` puts what it makes beside
`game.toml`, wherever it is run from, unless `-o` says where.

### With a template

Here is [Glass](https://www.ifarchive.org/if-archive/games/zcode/Glass.zblorb),
by Emily Short, made from the IF Archive. First a folder for it, and in it, a
template:

```
$ mkdir glass
$ cd glass
$ cambz-disc template https://www.ifarchive.org/if-archive/games/zcode/Glass.zblorb
fetched https://www.ifarchive.org/if-archive/games/zcode/Glass.zblorb
made game.toml: edit it, then cambz-disc --options game.toml
```

`game.toml` has every setting `cambz-disc` takes, each with a comment saying
what it does. What the story gives is filled in: here, from the Blorb, the
title, author, year and a line about the game. The rest are commented out with
`#`, and `cambz-disc` takes its default for them. Open `game.toml` in a text
editor, such as Notepad on Windows (`notepad game.toml`) or TextEdit on a Mac
(`open -e game.toml`). To use a setting, take away its `#` and change its
value. Glass's cover has shades of grey, so `auto` would make it black and
white by `floyd`; to try `ordered` instead, change

```toml
# dither = "auto"
```

to

```toml
dither = "ordered"
```

and save the file. Text goes in double quotes; a longer text, such as `about`,
may run over several lines between triple quotes, `"""`. Then make the disc,
with a preview of the picture:

```
$ cambz-disc --options game.toml --preview
Glass.zblorb: version 5, release 1, serial 061008, 184,320 bytes
  from its Blorb: Glass, by Emily Short, 2006, with a cover
picture: the Blorb's cover, 960 by 960, made 1-bit by ordered: 23,000 bytes of VDU codes in 5,817
preview: Glass-preview.png
a saved game takes 87 sectors, and this disc has 50 free: the readme says to save on another disc, or to install the game
made glass.ssd: GLASS, with glass-dat, its picture, install and readme; 50 sectors free
to play, with CAMBZ in drive 0 and this in drive 1: set dir dfs::1, then dfs::0.cambz glass-dat
made glass.zip, a zip for a hard disc or file server: CambZ, with glass-dat, its picture and readme
made glass.adl, an ADFS floppy for a hard disc or file server: CambZ, with glass-dat, its picture and readme
```

The folder `glass` now holds `game.toml`, the disc `glass.ssd`, the zip
`glass.zip`, the ADFS floppy `glass.adl` and `Glass-preview.png`, the picture
as CambZ will show it. If the picture is not right, change `dither` or
another setting in `game.toml`, and make the disc again with `--force`, which
replaces what was made before:

```
$ cambz-disc --options game.toml --preview --force
```

For a story file rather than a URL, put the story, and a picture if you have
one, in the game's folder and give the story's file name:
`cambz-disc template mystory.z5`. The picture is filled in if it is the only
one in the folder, or give it with `--art`. They may be elsewhere too:
`game.toml` names them from its own folder.

### On the command line

Without a template, give the story and any settings, as options, in one
command. `cambz-disc` asks for anything not given (the name on the disc, the
title, the author, the year, a line about the game and whether it saves),
offering a default from the story in brackets, which RETURN takes.
`--no-input` takes the defaults without asking. What it makes goes in the
current folder.

#### A story file, with a picture of your own

The release's Adventure disc is made this way, from `advent.z3`, from the IF
Archive, and a photograph of a lantern in a cave, both in `games/adventure/`.
Being a photograph, it is made 1-bit by `--dither floyd`, which keeps its shades
of grey as patterns of dots. A story file carries no author or year, so they
are typed in:

```
$ cambz-disc games/adventure/advent.z3 --art games/adventure/advent.png \
      --dither floyd --preview advent-preview.png
advent.z3: version 3, release 1, serial 151001, 66,414 bytes
picture: advent.png, 1200 by 900, made 1-bit by floyd: 11,347 bytes of VDU codes in 6,682
preview: advent-preview.png
Name on the disc [advent]:
Title [Advent]: ADVENTURE
Disc title [ADVENTURE]:
Author: Tara McGrew
Year: 2015
About the game: Adapted from Adventure by Willie Crowther and Don Woods (1977).
Can the game be saved? [Y/n]:
made advent.ssd: ADVENTURE, with advent-dat, its picture, install and readme; 506 sectors free
to play, with CAMBZ in drive 0 and this in drive 1: set dir dfs::1, then dfs::0.cambz advent-dat
made advent.zip, a zip for a hard disc or file server: CambZ, with advent-dat, its picture and readme
made advent.adl, an ADFS floppy for a hard disc or file server: CambZ, with advent-dat, its picture and readme
```

`advent-preview.png` is the picture as CambZ shows it while the game loads:

![Adventure's picture as CambZ shows it](docs/images/examples/advent-preview.png)

#### A Blorb, with its own cover

A story may come as a Blorb file (`.zblorb`): a package of the story with,
often, a cover picture and details such as its title and author. Given a Blorb,
`cambz-disc` takes the details as its defaults, and the cover as the picture
unless `--art` gives another. Here is
[Glass](https://www.ifarchive.org/if-archive/games/zcode/Glass.zblorb), by
Emily Short, from the IF Archive, where every answer is RETURN:

```
$ cambz-disc Glass.zblorb --preview glass-preview.png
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
made glass.zip, a zip for a hard disc or file server: CambZ, with glass-dat, its picture and readme
made glass.adl, an ADFS floppy for a hard disc or file server: CambZ, with glass-dat, its picture and readme
```

`glass-preview.png` is the cover as CambZ shows it, made 1-bit by `floyd`,
which `auto` chooses for a picture with shades of grey:

![Glass's cover as CambZ shows it](docs/images/examples/glass-preview.png)

Glass fills most of its disc, so a saved game, 87 sectors, does not fit beside
it: the readme says to save on another disc, giving its drive, as `save` then
`dfs::0.glass1-dat`, or to install the game on a hard disc or file server.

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
goes in two parts on the two sides of a double-sided disc, `NAME.dsd`, which
`cambz-disc` works out for itself. It is played once installed: its `install`
joins the parts on the hard disc or file server. Given `-o` without `.ssd` or
`.dsd`, `cambz-disc` adds the one the disc needs. The zip and the ADFS floppy
beside it have the story whole, so they need no joining.

### A zip and an ADFS floppy, for a hard disc or a file server

Beside the disc, `cambz-disc` writes the game twice more, as `install` would
leave it on a hard disc or a file server, in a directory `CambZ`, as the
release's zips have it:

- `NAME.zip`, a zip, for a RISC OS or other Acorn file server;
- `NAME.adl`, an ADFS L floppy, 640 KB, which a BBC Micro's ADFS and RISC OS
  both read, to copy from onto a Level 3 or RISC OS file server.

Each holds `NAME-dat`, the story whole, `NAME-pic`, the picture, if there is
one, and `NAME-txt`, a readme, each as Panos keeps it on ADFS or a file server,
in the directory of its type (`_dat.NAME`), with the RISC OS type Text. Unzip
the zip where CAMBZ is with !SparkFS or !SparkPlug, which keep the files'
types, or copy `CambZ` from the floppy there; then, in Panos:

```
set dir nfs:$.CambZ
cambz NAME-dat
```

Pandora, the 32016's firmware, cannot yet read an ADFS floppy for Panos, so
the floppy is for copying from on another machine for now, not for playing.

`--no-zip` and `--no-adfs` leave them out, as `zip = false` and `adfs = false`
do in an options file, and `--force` replaces them, as it replaces the disc.

### Stories and pictures from URLs

The story may be a URL rather than a file, such as one on the IF Archive, and
so may `--art`, the picture. `cambz-disc` fetches the file into a cache the
first time, and finds it there after: `~/Library/Caches/cambz-disc` on a Mac,
`~/.cache/cambz-disc` on Linux, or `$CAMBZ_DISC_CACHE`.

```
$ cambz-disc https://www.ifarchive.org/if-archive/games/zcode/Glass.zblorb --no-input
```

### Options from a file

`--options FILE` reads the options from a TOML file, so that a disc can be made
again without typing them. Each key is a long option without its `--`, and
`story` is the story; files are named from the options file's folder, and the
story and the picture may be URLs. Adventure's, `games/adventure/game.toml`,
holds the answers typed above:

```toml
# The story is from https://www.ifarchive.org/if-archive/games/zcode/advent.z3
story = "advent.z3"
art = "advent.png"
dither = "floyd"
name = "advent"
title = "ADVENTURE"
author = "Tara McGrew"
year = 2015
about = "Adapted from Adventure by Willie Crowther and Don Woods (1977)."

[catalogue]
name = "Adventure"
```

`cambz-disc --options games/adventure/game.toml` makes the disc and asks
nothing, and puts it, its zip and its ADFS floppy beside the file, in
`games/adventure/`, unless `-o` says where. An option given on the command line
as well wins over the file's. `cambz-disc` ignores the `[catalogue]` table,
which is for the build.

`cambz-disc template STORY` writes a `game.toml` to start from, as
[With a template](#with-a-template) shows. It fills in what the story gives:
the name on the disc and the title, from the file's name or from a Blorb, with
a Blorb's author, year and headline, and the picture beside the story, if
there is just one. STORY and `--art` may be URLs, which go into `game.toml` as
they are: the template fetches the story only to read it. `game.toml` goes
beside a story file, or for a URL, in the current folder (`-o FILE` puts it
elsewhere, and `-o -` on the screen).

### Adding a game to the release

Each game in the release is a folder in [`games/`](games/README.md), named for
its disc, holding `game.toml`, and its story and its picture unless they are
URLs. To add one, make its folder and run `cambz-disc template` there on the
story, a file in the folder or a URL, as [With a template](#with-a-template)
does, and edit the `game.toml` it writes:

```
$ mkdir games/glass
$ cd games/glass
$ cambz-disc template https://www.ifarchive.org/if-archive/games/zcode/Glass.zblorb
```

`tools/make-discs.sh games` then makes its disc, and the games' zip and this
README take it in. Its `[catalogue]` gives its name in this README.
[games/README.md](games/README.md) lists the keys.

The build fetches the stories and pictures that are URLs into
`build/downloads/` (`tools/fetch-stories.sh`). A game whose story or picture
cannot be fetched is left out of the build with a warning, except on GitHub
Actions, or with `CAMBZ_STRICT=1`, where it stops the build.

A game here goes into the release, so it must be one its author allows to be
given away. A game you may only play goes in `games-local/`, in the same form.
git ignores that folder. The build makes the game's disc and puts it in the
games' zip, but it is not in this README or in a release.

## Building

The discs are made on a modern machine, with [uv](https://docs.astral.sh/uv/)
for the Python tools and [oaknut](https://pypi.org/project/oaknut-disc/) for
the DFS images:

```sh
tools/fetch-stories.sh          # the games' stories and the conformance tests, from the IF Archive
tools/build-panos.sh            # build CambZ with Acorn's compiler, on an emulated machine
tools/make-discs.sh program     # dist/cambz-2026_4.ssd
tools/make-discs.sh games       # dist/adventure-2026_4.ssd and the others
tools/make-discs.sh archives    # dist/cambz-2026_4.zip and the others, for Econet
```

`tools/build-panos.sh` does what someone with the source disc would do on a
real machine: it puts `dist/cambz-source-2026_4.dsd` in the drive, runs its
`install` to copy the source to the hard disc, and runs `build` there, compiling each
module with `cc` and linking them. It takes about four minutes with Beebium at
ten times a real machine's speed.

## Testing

The same source builds on the host, with the options that make clang behave
most like Acorn's compiler:

```sh
tools/check-host.sh             # build with make, play each test, compare transcripts
tools/check-panos.sh            # play the same tests on Panos; the transcripts must match
uv run pytest tests             # test cambz-disc and the games' game.toml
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

The version, such as 2026.4, is the year and the release within it, kept by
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
| `games/` | the games, a folder each, for their discs, their zip and this README ([games/README.md](games/README.md)) |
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

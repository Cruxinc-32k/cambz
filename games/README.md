# The games

Each folder here is one of the games CambZ is published with. The build
(`tools/make-discs.sh games`) makes each folder into a disc, `FOLDER-VERSION.ssd`,
or `.dsd` for a game too big for one side. The games' zip for an Econet file
server (`tools/make-discs.sh archives`) holds them all, and the README lists
them (`tools/generate_readme.py`).

To add a game, make a folder named for its disc, in lower-case letters, digits,
`-` and `_`, holding:

- the story file: `.z3`, `.z5` or another version from 1 to 5, or a `.zblorb`;
- a picture to show while it loads, if it is to have one;
- `game.toml`, which says what to do with them.

`cambz-disc template games/lighthouse/lighthouse.z5` writes a `game.toml` to
start from. It fills in what it can from the story and from the picture beside
it, and lists the other options, commented out, each with what it does. The
story may be a URL, and so may the picture, given with `--art`: run in the
game's folder, `cambz-disc template https://example.org/games/lighthouse.z5
--art https://example.org/games/keeper.jpg` fetches both into `downloads/` and
fills in `story-url` and `art-url`, so that the build fetches them, and the
repository need not keep them. With `--keep`, it fetches them into the folder
itself instead, to be committed, and still records the URLs. Edit
it: check the title and the `[catalogue]` name, and give the author and the
year. Here it might become:

```
games/lighthouse/
    game.toml
    lighthouse.z5
    keeper.jpg
```

```toml
story = "lighthouse.z5"
art = "keeper.jpg"
name = "lightho"
title = "THE LIGHTHOUSE"
author = "A. N. Author"
year = 2026
about = "It may be given away, but not sold."

[catalogue]
name = "The Lighthouse"
```

Then `tools/make-discs.sh games` makes `dist/lighthouse-VERSION.ssd`. To try the
disc first, run `cambz-disc --options games/lighthouse/game.toml`. It asks for
nothing `game.toml` gives, so add `--preview` to see the picture, and
`--no-input` to ask nothing at all.

## game.toml

Apart from `[catalogue]`, `game.toml` holds options for `cambz-disc`. Each key
is a long option without its `--`, such as `author` for `--author` or
`save-note` for `--save-note`, and `story` is the story file. Files are named
from the game's folder. A flag is `true` or `false`: `invert = true`, or for
`--saves`/`--no-saves`, `saves = false`. `cambz-disc make --help` lists the options.

| key | |
|---|---|
| `story` | the story file (required) |
| `name` | its name on the disc, `NAME-dat`: at most 7 lower-case letters and digits (required) |
| `title` | its title, for the readme and the installer (required) |
| `disc-title` | the disc's title, if not the title: at most 12 characters |
| `author`, `year` | for the readme |
| `about` | a sentence or two for the readme, such as the terms on which the game may be copied |
| `saves`, `save-note` | `saves = false` for a game that cannot be saved; `save-note`, the readme's words about saving, in place of the usual ones |
| `art` | the picture, in any common format; without it a Blorb's cover is used, or CambZ's own picture |
| `dither`, `fit`, `align`, `crop`, `invert` | how the picture is made black and white and fitted to the screen |

`[catalogue]` is for the build, and `cambz-disc` ignores it:

| key | |
|---|---|
| `name` | the game's name in the README, such as `Déjà Vu` (required) |
| `double-sided` | `true` for a game too big for one side of a floppy. Its disc is a `.dsd`, and the README says it must be installed. `cambz-disc` says when a story needs it, and the build stops if it is wrong. |
| `story-url` | where the story came from: `tools/fetch-stories.sh` fetches it from there if it is missing |
| `art-url` | where the picture came from, which `tools/fetch-stories.sh` fetches in the same way, to the file `art` names |

The story and the picture are each either kept in the game's folder, committed
with the rest, as the games here are, or fetched. With a `story-url`,
`tools/fetch-stories.sh` fetches a missing story to where `story` says, and with
an `art-url`, a missing picture to where `art` says. git ignores `downloads/` in
a game's folder, so a file to be fetched rather than kept goes there:

```toml
story = "downloads/lighthouse.z5"
art = "downloads/keeper.jpg"

[catalogue]
name = "The Lighthouse"
story-url = "https://example.org/games/lighthouse.z5"
art-url = "https://example.org/games/keeper.jpg"
```

If a file cannot be fetched, `fetch-stories.sh` warns, and the build leaves
the game out, with a warning, rather than stopping; a game whose picture is
missing is left out too, rather than shown with CambZ's own. A strict build
stops instead, so that a release has every game the README lists: GitHub
Actions' is strict (it sets `CI=true`), and `CAMBZ_STRICT=1` makes any build so.

Either way the story and the picture go into the release, so every game here
must be one its author allows to be given away, and its picture one that may be
given away with it. The games here give the `story-url` they came from, on the
IF Archive, though the repository keeps them.

## Games of your own

A game you may play but not give away, such as one of Infocom's, goes in
`games-local/`, beside `games/`, in a folder like those here. git ignores
`games-local/`. The build makes its disc and puts it in the games' zip, but it
is not in the README, and it is never in a release, because the release is
built from the repository.
